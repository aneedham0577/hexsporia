shader_type canvas_item;

uniform sampler2D screen_texture : hint_screen_texture, repeat_disable, filter_linear_mipmap;
uniform float curvature : hint_range(0.0, 0.15) = 0.035;
uniform float scanline_strength : hint_range(0.0, 0.4) = 0.09;
uniform float vignette_strength : hint_range(0.0, 1.0) = 0.28;
uniform float chromatic_aberration : hint_range(0.0, 0.01) = 0.0012;
uniform float grille_strength : hint_range(0.0, 0.25) = 0.06;

vec2 curve_uv(vec2 uv) {
	vec2 centered = uv * 2.0 - 1.0;
	centered *= 1.0 - curvature * 0.9;
	vec2 offset = centered.yx / 5.0;
	centered = centered + centered * offset * offset * (curvature * 18.0);
	return clamp(centered * 0.5 + 0.5, vec2(0.001), vec2(0.999));
}

void fragment() {
	vec2 uv = curve_uv(SCREEN_UV);
	if (uv.x < 0.0 || uv.x > 1.0 || uv.y < 0.0 || uv.y > 1.0) {
		COLOR = vec4(0.015, 0.02, 0.03, 1.0);
	} else {
		float r = texture(screen_texture, uv + vec2(chromatic_aberration, 0.0)).r;
		float g = texture(screen_texture, uv).g;
		float b = texture(screen_texture, uv - vec2(chromatic_aberration, 0.0)).b;
		vec3 col = vec3(r, g, b);

		// Subtle scanlines
		float scan = sin(uv.y * 720.0 * 3.14159) * 0.5 + 0.5;
		col *= 1.0 - scanline_strength * (1.0 - scan);

		// Subtle arcade phosphor aperture grille
		float grille = sin(FRAGCOORD.x * 2.094395) * 0.5 + 0.5;
		col *= 1.0 - grille_strength * (1.0 - grille);

		// Soft corner vignette
		vec2 vig_uv = uv * (1.0 - uv.yx);
		float vig = clamp(pow(vig_uv.x * vig_uv.y * 15.0, 0.25), 0.0, 1.0);
		col *= mix(1.0 - vignette_strength, 1.0, vig);

		COLOR = vec4(col, 1.0);
	}
}
