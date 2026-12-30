"""Standalone HLSL syntax/type check. The UE material cook is a separate required test."""

import argparse
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]

INPUTS = """
#define UE_MATERIAL 1
#define Texture2DSample(t,s,u) t.Sample(s,u)
#define Texture2DSampleLevel(t,s,u,l) t.SampleLevel(s,u,l)
struct PixelFrame { float3x3 TangentToWorld; };
cbuffer LocalFrame { PixelFrame Parameters; };
struct Inputs {
    float2 uv : TEXCOORD0;
    float2 aux : TEXCOORD1;
    float4 paint : COLOR0;
    float3 world : TEXCOORD2;
    float3 normal : TEXCOORD3;
};
cbuffer Scene : register(b0) {
    float TickTime; float3 InkColor; float3 Coating;
    float3 Breeze; float WaterDepthCm; float WaterLevel; float4 SurfaceUV; float SurfaceStep; float4 WindUV;
    float4 Discharge; float4 PoolUV; float4 FlightTime;
};
Texture2D SurfaceField; SamplerState SurfaceFieldSampler;
Texture2D PoolField; SamplerState PoolFieldSampler;
Texture2D Chop; SamplerState ChopSampler;
Texture2D RippleField; SamplerState RippleFieldSampler;
"""
ALIASES = """
    float2 UvA = input.uv, UvB = input.aux;
    float3 VertexTint = input.paint.rgb;
    float Fourth = input.paint.a;
    float3 WorldCm = input.world;
    float3 PixNormalWS = input.normal;
    float3 ToViewer = normalize(-input.world);
    float3 ToSun = normalize(Breeze);
"""


def validate(compiler, cross=None):
    shaders = PROJECT / "Shaders"
    materials = json.loads((PROJECT / "SourceArt/materials.json").read_text())
    kinds = {}
    for m in materials.values():
        keys = sorted(m["textures"])
        if kinds.setdefault(m["type"], keys) != keys:
            raise ValueError("Different texture slots share a master: " + m["type"])
    with tempfile.TemporaryDirectory() as wd:
        temp = Path(wd)

        def compile_one(code, name, stage, textures=()):
            path = temp / f"{name}.{stage}.hlsl"
            path.write_text(code)
            output = path.with_suffix(".spv")
            result = subprocess.run(
                [
                    compiler,
                    "-D",
                    "--auto-map-bindings",
                    "--auto-map-locations",
                    "-V",
                    "-S",
                    stage,
                    "-e",
                    "Main",
                    path,
                    "-o",
                    output,
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            if result.returncode or not output.is_file() or "WARNING:" in result.stdout:
                raise ValueError(f"{name} {stage}\n{result.stdout}\n{result.stderr}")
            if cross:
                # The exporter can still supply the maps after someone replaces
                # the surface shader with a flat colour. Check live resources in
                # the compiled fragment, including roughness and normal outputs.
                if textures:
                    reflection = json.loads(
                        subprocess.check_output([cross, output, "--reflect"])
                    )
                    live = {r["name"] for r in reflection.get("separate_images", [])}
                    missing = set(textures) - live
                    if missing:
                        raise ValueError(
                            f"{name} unused surface maps {sorted(missing)}"
                        )
                subprocess.run(
                    [
                        cross,
                        output,
                        "--msl",
                        "--msl-version",
                        "23000",
                        "--output",
                        path.with_suffix(".metal"),
                    ],
                    check=True,
                )

        beam = (
            """
cbuffer Air { float3 StartCm; float Radius; float3 EndCm; float Flux; float3 Fog; float Anisotropy; float3 EyeCm; };
float3 Main(float3 WorldCm : TEXCOORD0) : SV_Target {
"""
            + (shaders / "Beam.hlsl").read_text()
            + "}\n"
        )
        compile_one(beam, "Beam", "frag")
        volume = (
            """
#define Texture3DSampleLevel(t,s,u,l) t.SampleLevel(s,u,l)
Texture3D Aerosol; SamplerState AerosolSampler;
cbuffer Plume { float3 CenterCm; float InvExtentCm; float3 FlameRGB; };
float3 Gas(float3 WorldCm, out float3 extinction, out float3 radiance) {
"""
            + (shaders / "Smoke.hlsl").read_text()
            + """
}
float4 Main(float4 position : SV_Position) : SV_Target {
    float3 extinction, radiance;
    float3 color = Gas(position.xyz, extinction, radiance);
    return float4(color * extinction + radiance, 1.);
}
"""
        )
        compile_one(volume, "Smoke", "frag")
        waves = (shaders / "LakeWaves.hlsl").read_text()
        pool = (shaders / "Plunge.hlsl").read_text()
        outflow = (shaders / "Outflow.hlsl").read_text()
        for kind, textures in kinds.items():
            code = INPUTS + "".join(
                f"Texture2D {t}; SamplerState {t}Sampler;\n" for t in textures
            )
            code += """
struct Pixel { float4 color : SV_Target0; float4 brdf : SV_Target1; float3 normal : SV_Target2; };
Pixel Main(Inputs input) {
    float3 hue = InkColor.rgb, finish = float3(Coating.xy,0.41), bump = float3(0,0,1);
    float coverage = 1., ao = 1.;
"""
            bank = kind in ("Terrain", "Bedrock", "Patina", "Rush")
            code += ALIASES + (waves if bank or kind == "Reservoir" else "")
            if kind == "Reservoir":
                code += pool
            if bank:
                code += (shaders / "Shore.hlsl").read_text()
            code += (shaders / (kind + ".hlsl")).read_text()
            code += "    Pixel px; px.color=float4(hue,coverage); px.brdf=float4(finish,ao); px.normal=bump; return px;\n}\n"
            maps = textures
            if kind == "Reservoir":
                maps = ["SurfaceField", "Chop", "RippleField", "PoolField"]
            elif kind == "Spillway":
                maps = ["RippleField"]
            compile_one(code, kind, "frag", maps)
        variants = ["Grass", "Fern", "Leaves", "Rush", "Reservoir", "Spillway"]
        for kind in variants:
            code = (
                INPUTS
                + f"#define RW_{kind} 1\nfloat3 Offset(Inputs input) {{\n"
                + ALIASES
            )
            if kind == "Reservoir":
                code += waves + pool + (shaders / "WindDisplacement.hlsl").read_text()
            elif kind == "Spillway":
                code += "float2 VelocityXY=input.uv, VelocityAge=input.aux; float Delta=FlightTime.x;\n" + outflow
            else:
                code += (shaders / "Motion.hlsl").read_text()
            code += "}\nfloat4 Main(Inputs input):SV_Position {return float4(input.world+Offset(input),1.);}\n"
            compile_one(code, kind, "vert")
        if cross:
            app = temp / "metal_check"
            subprocess.run(
                ["swiftc", Path(__file__).with_name("metal_check.swift"), "-o", app],
                check=True,
            )
            subprocess.run([app, *sorted(temp.glob("*.metal"))], check=True)
    print(f"HLSL fragment={len(kinds) + 2} vertex={len(variants)} errors=0")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--compiler",
        default=shutil.which("glslang") or shutil.which("glslangValidator"),
    )
    parser.add_argument(
        "--spirv-cross",
        help="cross-compile each stage and load it on the actual Mac GPU",
    )
    args = parser.parse_args()
    if not args.compiler:
        parser.error("Specify --compiler /path/to/glslang with HLSL support")
    validate(args.compiler, args.spirv_cross)
