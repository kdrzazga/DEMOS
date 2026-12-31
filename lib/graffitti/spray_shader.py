from lib.shader import ShaderProgram

VERTEX_SOURCE = """
#version 120
varying vec2 texture_point;
void main() {
	texture_point = gl_MultiTexCoord0.xy;
	gl_Position = gl_ModelViewProjectionMatrix * gl_Vertex;
}
"""

FRAGMENT_SOURCE = """
#version 120
uniform sampler2D art;
uniform sampler2D paint_order;
uniform float progress;
uniform float opacity;
uniform float feather;
uniform float outline_brightness;
varying vec2 texture_point;
void main() {
	vec4 color = texture2D(art, texture_point);
	vec4 order_and_outline = texture2D(paint_order, texture_point);
	float order = order_and_outline.r;
	float outline_strength = order_and_outline.a;
	vec3 outlined = color.rgb + (vec3(1.0) - color.rgb) * outline_strength * outline_brightness;
	float paint_front = progress * (1.0 + feather);
	float coverage = clamp((paint_front - order) / feather, 0.0, 1.0);
	float wet_glow = coverage * (1.0 - coverage) * 0.6;
	vec3 sprayed = mix(outlined, vec3(1.0), wet_glow * step(0.001, progress) * (1.0 - step(1.0, progress)));
	gl_FragColor = vec4(sprayed, color.a * coverage * opacity);
}
"""


class SprayShader(ShaderProgram):

	def __init__(self):
		super().__init__(VERTEX_SOURCE, FRAGMENT_SOURCE)
		self.feather = 0.07
		super().use()
		self.set_int("art", 0)
		self.set_int("paint_order", 1)
		self.release()

	def use(self):
		super().use()
		self.set_float("feather", self.feather)

	def apply(self, progress, opacity, outline_brightness):
		self.set_float("progress", progress)
		self.set_float("opacity", opacity)
		self.set_float("outline_brightness", outline_brightness)
