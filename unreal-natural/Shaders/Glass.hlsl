// Thin transmission uses the spectral throughput parameter directly.
// The diffuse lobe belongs only to matter suspended in a water parcel.
hue = float3(.49, .54, .53);
coverage = Coating.x;
finish = float3(0., Coating.y, Coating.z);
