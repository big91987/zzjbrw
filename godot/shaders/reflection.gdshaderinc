// WaterSurface excludes its own layer in the mirrored camera only. A
// normal camera can also be below sea level, e.g. inside the workings.
bool water_reflection(uint visible_layers) {
	return (visible_layers & (1u << 17u)) == 0u;
}
