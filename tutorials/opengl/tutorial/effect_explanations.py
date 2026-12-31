from tutorial.explained_code import Explanation

EFFECT_EXPLANATIONS = {
    "lesson16_tunnel.py": [
        Explanation(
            "MovingFloor.__init__", "upload_surface", "GL_REPEAT",
            "The picture has only four squares. "
            "GL_REPEAT lays it again and again, like tiles, when u or v goes past 1.0."),
        Explanation(
            "MovingFloor.__init__", "self.tiles =", "How many tiles",
            "Places in the picture for the corners: u from 0 to 4 and v from 0 to 20.\n"
            "The picture appears 4 times across and 20 times along the floor."),
        Explanation(
            "MovingFloor.update", "self.travelled +=", "The distance walked",
            "Grows with time. Nothing in the scene moves, only this number."),
        Explanation(
            "MovingFloor.enable_fog", "", "Fog",
            "Mixes every pixel with the colour of the fog, depending on its distance from the eye.\n"
            "It hides the end of the floor, so it seems to go on forever."),
        Explanation(
            "MovingFloor.enable_fog", "GL_FOG_MODE", "How the fog grows",
            "GL_LINEAR: evenly from the start distance to the end distance. "
            "GL_EXP and GL_EXP2 get thicker along a curve and use a density instead."),
        Explanation(
            "MovingFloor.enable_fog", "GL_FOG_START", "Where the fog starts",
            "Closer than 3 units there is no fog at all."),
        Explanation(
            "MovingFloor.enable_fog", "GL_FOG_END", "Where nothing is visible",
            "From 25 units on you see only the colour of the fog."),
        Explanation(
            "MovingFloor.enable_fog", "GL_FOG_COLOR", "The colour of the fog",
            "It should be the same as the background. "
            "Then distant things melt into it instead of becoming black shapes."),
        Explanation(
            "MovingFloor.draw", "glMatrixMode(GL_TEXTURE)", "glMatrixMode(GL_TEXTURE)",
            "The third matrix, after projection and modelview. "
            "It moves places in the picture, not places in space."),
        Explanation(
            "MovingFloor.draw", "glTranslatef", "Slide the texture",
            "The same command as always, but now it is added to u and v. "
            "The picture slides towards you, and it feels as if you walk forward."),
        Explanation(
            "MovingFloor.draw", "glMatrixMode(GL_MODELVIEW)", "Go back!",
            "Without this line every later glTranslatef would still move textures instead of things."),
        Explanation(
            "BallTunnel", "", "Your own thing in the tunnel",
            "OpenGlTunnel calls draw_inside() after the walls. "
            "Override it to put something in. Retro Glasses does this with the Amiga ball."),
        Explanation(
            "BallTunnel.draw_inside", "glEnable(GL_DEPTH_TEST)", "Depth for the ball",
            "The tunnel draws its walls without the depth test. "
            "The ball needs it, or its back would be drawn over its front."),
        Explanation(
            "TunnelScene.draw", "glClearColor", "Black, like the fog",
            "The background has the colour of the fog, so the far end is invisible."),
        Explanation(
            "TunnelScene.draw", "glGetIntegerv", "glGetIntegerv(GL_VIEWPORT)",
            "Asks OpenGL which part of the window it draws in: left, bottom, width, height.\n"
            "The tunnel needs the size to keep the right proportions."),
    ],
    "lesson17_saturn.py": [
        Explanation(
            "SimplePlanet.__init__", "gluQuadricTexture", "gluQuadricTexture(quadric, GL_TRUE)",
            "Tells GLU to send glTexCoord2f as well, "
            "so a picture can be wrapped around the sphere as in lesson 7."),
        Explanation(
            "SimplePlanet.striped_pixels", "", "A picture from a formula",
            "No image file. numpy calculates all 128 x 256 pixels at once, without a Python loop.\n"
            "The result is an array: rows, columns, and red, green, blue, alpha."),
        Explanation(
            "SimplePlanet.striped_pixels", "numpy.meshgrid", "numpy.meshgrid",
            "Makes two tables of the size of the picture. "
            "For every pixel one holds its longitude, the other its latitude."),
        Explanation(
            "SimplePlanet.striped_pixels", "wobble =", "Wavy stripes",
            "Bends the stripes a little along the way around. "
            "Straight stripes would look the same from every side, and you would not see the planet spin."),
        Explanation(
            "SimplePlanet.striped_pixels", "light_share =", "Stripes from a sine",
            "The sine goes between -1 and 1, this changes it to 0 and 1: "
            "how much of the light colour the pixel gets."),
        Explanation(
            "SimplePlanet.striped_pixels", "pixels[:, :, :3] =", "Mix two colours",
            "dark + (light - dark) * share, for all the pixels at once.\n"
            "None adds a dimension, so one share is used for red, green and blue. "
            "Alpha stays 255, solid."),
        Explanation(
            "SimplePlanet.draw_globe", "glRotatef(-90.0", "Poles up and down",
            "GLU builds a sphere with its poles along z. This turn stands it up."),
        Explanation(
            "SimplePlanet.draw_moon", "glRotatef", "1. Turn",
            "First turn by the angle of the moon..."),
        Explanation(
            "SimplePlanet.draw_moon", "glTranslatef", "2. Move away",
            "...then go out along the turned x axis. When the angle grows, the moon goes around: an orbit.\n"
            "In the other order it would only spin in one place."),
        Explanation(
            "SimplePlanet.draw_ring", "glDisable(GL_LIGHTING)", "No light on the ring",
            "The ring sends no normals, so lighting would give it a wrong brightness."),
        Explanation(
            "SimplePlanet.draw_ring", "glDepthMask(GL_FALSE)", "Do not write depth",
            "The ring is see-through, as the triangle in lesson 3. "
            "The planet still hides the part of the ring behind it, because depth is still checked."),
        Explanation(
            "SimplePlanet.draw_ring", "glBegin(GL_QUAD_STRIP)", "glBegin(GL_QUAD_STRIP)",
            "A ribbon of rectangles: every new pair of vertices adds one. "
            "Here each pair is an inner and an outer point of the ring."),
        Explanation(
            "SimplePlanet.draw_ring", "glColor4f(*self.ring_color, 0.15)", "Fading outwards",
            "Alpha is 0.7 inside and 0.15 outside. OpenGL blends it smoothly between them."),
        Explanation(
            "SimplePlanet.draw", "", "The ring goes last",
            "First the solid globe and moon, then the see-through ring, "
            "so there is already something to see through it."),
        Explanation(
            "SaturnScene.__init__", "Saturn(", "Saturn from lib",
            "The real distances are too big for one picture: Titan is 20 Saturn radii away.\n"
            "compression 0.5 takes the square root of the distance, "
            "and size_boost makes the moons 5 times bigger than they should be."),
        Explanation(
            "SaturnScene.draw", "glDisable", "Clean up",
            "Saturn leaves the lighting on, so we switch it off for whatever is drawn next."),
    ],
    "lesson18_first_shader.py": [
        Explanation(
            "VERTEX_SOURCE", "", "The vertex shader",
            "A small program in the GLSL language. The graphics card runs it once for every vertex. "
            "Its job is to say where the vertex lands on the screen.\n"
            "For Python it is only text. #version 120 must be its first line: an old GLSL "
            "that still works together with glBegin and glVertex."),
        Explanation(
            "VERTEX_SOURCE", "varying vec2 place;", "varying",
            "A value passed from the vertex shader to the fragment shader. "
            "Between the vertices it changes smoothly, like the colours in lesson 2.\n"
            "vec2 means two numbers."),
        Explanation(
            "VERTEX_SOURCE", "place =", "The place in the rectangle",
            "gl_MultiTexCoord0 is what glTexCoord2f sent: from (0, 0) to (1, 1)."),
        Explanation(
            "VERTEX_SOURCE", "gl_Position =", "gl_Position",
            "The result of the vertex shader. "
            "The matrix holds the camera and all the moves and turns, gl_Vertex is what glVertex3f sent.\n"
            "Until now OpenGL did this for you."),
        Explanation(
            "FRAGMENT_SOURCE", "", "The fragment shader",
            "Runs once for every pixel of the shape and returns its colour. "
            "The graphics card calculates a great many pixels at the same time."),
        Explanation(
            "FRAGMENT_SOURCE", "uniform float time;", "uniform",
            "A value sent from Python, the same for all the pixels. "
            "Here it is the time, and it makes the picture move."),
        Explanation(
            "FRAGMENT_SOURCE", "varying vec2 place;", "From the vertex shader",
            "The same name as above. Each pixel gets its own place between the corners."),
        Explanation(
            "FRAGMENT_SOURCE", "float from_center", "distance(a, b)",
            "A function built into GLSL. It gives the rings that go out from the middle."),
        Explanation(
            "FRAGMENT_SOURCE", "float wave", "Four waves added",
            "One goes sideways, one up and down, one diagonally and one in rings. "
            "Adding time inside the sine makes them travel, as in lesson 9.\n"
            "The sum is the old demo scene effect called plasma."),
        Explanation(
            "FRAGMENT_SOURCE", "vec3 shifts", "vec3",
            "Three numbers in one variable. One shift for red, one for green, one for blue."),
        Explanation(
            "FRAGMENT_SOURCE", "vec3 color", "A wave becomes a colour",
            "GLSL calculates red, green and blue together. "
            "The shifts make each of them brightest in a different place, which gives the rainbow."),
        Explanation(
            "FRAGMENT_SOURCE", "gl_FragColor =", "gl_FragColor",
            "The colour of this one pixel: red, green, blue, alpha.\n"
            "The graphics card writes it straight to the picture. It never waits in RAM."),
        Explanation(
            "PlasmaScene.__init__", "ShaderProgram(", "Compile the shaders",
            "Until now the shaders were only text. "
            "Here the driver translates them into a program for the graphics card.\n"
            "An error in GLSL shows up here, when the demo starts, and not in Python's own check."),
        Explanation(
            "PlasmaScene.draw_shape", "draw_textured_rectangle", "Only four corners",
            "Python sends just four vertices. All the detail is made on the graphics card."),
        Explanation(
            "PlasmaScene.draw", "", "Graphics card or processor?",
            "The processor sends one number and four corners. The graphics card calculates every pixel.\n"
            "In lesson 17 numpy calculated the picture in RAM and glTexImage2D uploaded it. "
            "Here there is no pixel array and no upload."),
        Explanation(
            "PlasmaScene.draw", "self.program.use", "use(): this line decides",
            "From now on our shaders choose the colours. "
            "Without it the same rectangle would have one plain colour.\n"
            "glColor, lighting and textures have no effect unless the shader uses them."),
        Explanation(
            "PlasmaScene.draw", "self.program.set_float", "set_float(name, value)",
            "Sends the time to the uniform called time. The program must be in use at this moment."),
        Explanation(
            "PlasmaScene.draw", "self.program.release", "release()",
            "Goes back to the drawing we know from the earlier lessons."),
    ],
    "lib/tunnel.py": [
        Explanation(
            "", "class OpenGlTunnel", "class OpenGlTunnel",
            "Two walls, a ceiling and a floor that never move. "
            "Their textures slide, and the camera only sways a little."),
        Explanation(
            "OpenGlTunnel.draw", "glPushAttrib", "glPushAttrib(GL_ALL_ATTRIB_BITS)",
            "Saves the settings: what is enabled, colours, blending, fog. glPopAttrib at the end restores them.\n"
            "The tunnel can change anything and the rest of the demo will not notice."),
        Explanation(
            "OpenGlTunnel.draw", "gluPerspective", "Its own lens",
            "A 60 degree view instead of 45 makes the tunnel look deeper and faster."),
        Explanation(
            "OpenGlTunnel.draw", "self.travelled / self.tile_size", "The whole movement",
            "Slides the textures of all the walls. "
            "Dividing by the size of a tile changes metres walked into tiles walked."),
        Explanation(
            "OpenGlTunnel.draw", "self.draw_inside()", "Your place",
            "Called when the walls are ready. Empty here, the lesson puts a ball in it."),
        Explanation(
            "OpenGlTunnel", "def wall_brightness", "Fading in",
            "Goes from 0 to 1 in half a second. "
            "The colour multiplies the texture, so the tunnel comes out of the dark."),
        Explanation(
            "OpenGlTunnel", "def look", "Swaying",
            "Three sines with different speeds move the eye and tilt the head. "
            "Their speeds do not match, so the movement does not seem to repeat."),
        Explanation(
            "OpenGlTunnel.look", "gluLookAt", "gluLookAt(eye, target, up)",
            "Places the camera with nine numbers: where the eye is, "
            "what it looks at and which way is up."),
        Explanation(
            "OpenGlTunnel", "def emit_surface", "One wall",
            "A long strip divided into 40 segments. "
            "The place in the texture grows with the depth, so the tiles have the same size everywhere."),
        Explanation(
            "OpenGlTunnel.repeating_texture", "GL_LINEAR_MIPMAP_LINEAR", "Mipmaps",
            "Smaller copies of the picture for distant places. "
            "Without them the far tiles would flicker."),
        Explanation(
            "OpenGlTunnel.repeating_texture", "gluBuild2DMipmaps", "gluBuild2DMipmaps(...)",
            "Makes all the smaller copies: 64 x 64, 32 x 32 and so on down to one pixel, "
            "and uploads them together with the picture."),
    ],
    "lib/space/saturn.py": [
        Explanation(
            "Saturn.__init__", "self.band_palette =", "Colours of the clouds",
            "Five colours from brown to cream. The calculated value of a pixel picks a place between them."),
        Explanation(
            "Saturn.__init__", "self.moon_data =", "Real moons",
            "Name, radius in km, distance in km, days for one orbit, tilt, colour and starting angle."),
        Explanation(
            "Saturn", "def _build_moons", "Kilometres into the scene",
            "Everything is divided by the real radius of Saturn. "
            "The settings from the constructor then bring the moons closer and make them bigger."),
        Explanation(
            "Saturn", "def _zonal_noise", "Clouds from random numbers",
            "Small random tables are stretched to the size of the picture and added, "
            "each finer and weaker than the one before.\n"
            "They have more rows than columns, so the clouds are stretched along the stripes."),
        Explanation(
            "Saturn._build_surface", "bands = (0.55", "Many stripes together",
            "Four sines of the latitude, from wide to narrow. "
            "In the lesson there was only one."),
        Explanation(
            "Saturn._build_surface", "hex_edge = self.hex_apothem", "The hexagon",
            "Saturn really has a storm with six sides at its north pole. "
            "This formula draws its edge."),
        Explanation(
            "Saturn", "def _ring_density", "Real gaps",
            "How dense the ring is at each distance from the planet. "
            "The very low value from 1.95 to 2.02 is the Cassini gap."),
        Explanation(
            "Saturn", "def _build_rings", "Many thin rings",
            "109 narrow strips, one next to another, in one display list. "
            "Each takes its colour and alpha from the density."),
        Explanation(
            "Saturn", "def _draw_rings", "The same as in the lesson",
            "No light, no writing of depth, blending on. Then everything is put back."),
        Explanation(
            "Saturn.draw", "self.tilt", "The tilt",
            "Everything drawn after this line is tilted by 26.7 degrees: the planet, the moons and the rings."),
        Explanation(
            "Saturn.draw", "glScalef", "A flat planet",
            "Saturn spins so fast that it is 10% flatter at the poles. "
            "The poles are along z here, so only z is made smaller."),
        Explanation(
            "Saturn.draw", "self._draw_rings()", "Rings last",
            "After the planet and the moons, because the rings are see-through."),
    ],
    "lib/space/moon.py": [
        Explanation(
            "Moon", "def update", "Going around",
            "The angle grows with time. The speed is in degrees per second."),
        Explanation(
            "Moon.draw", "glRotatef(self.inclination", "Tilt of the orbit",
            "Tilts the whole path of the moon before anything else."),
        Explanation(
            "Moon.draw", "glRotatef(self.angle", "Turn, then move away",
            "The same two steps as draw_moon in the lesson."),
        Explanation(
            "", "class EarthMoon(Moon)", "The moon of the Earth",
            "The same orbit, but with a picture of the real surface on the sphere."),
    ],
    "lib/shader.py": [
        Explanation(
            "ShaderProgram.__init__", "glCreateProgram", "glCreateProgram()",
            "An empty program. The compiled shaders are put into it below."),
        Explanation(
            "ShaderProgram.__init__", "glAttachShader", "glAttachShader(program, shader)",
            "Adds one shader to the program, first the vertex shader, then the fragment shader."),
        Explanation(
            "ShaderProgram.__init__", "glLinkProgram", "glLinkProgram(program)",
            "Joins the two shaders and checks that they fit, "
            "for example that each varying has the same type in both."),
        Explanation(
            "ShaderProgram.compile", "glShaderSource", "Text into the shader",
            "Hands over the GLSL text, exactly as it stands in the Python string."),
        Explanation(
            "ShaderProgram.compile", "if not glGetShaderiv", "Did it work?",
            "OpenGL does not stop when a shader has an error, you have to ask. "
            "Here the message of the compiler becomes a Python error, so you can read what is wrong."),
        Explanation(
            "ShaderProgram", "def use", "glUseProgram",
            "Switches the drawing to this program."),
        Explanation(
            "ShaderProgram", "def release", "glUseProgram(0)",
            "0 means no program, so the classic OpenGL draws again."),
        Explanation(
            "ShaderProgram", "def location", "Where is this uniform?",
            "OpenGL knows uniforms by number. "
            "The number is asked for once and remembered in a dictionary, because asking is slow."),
        Explanation(
            "ShaderProgram", "def set_float", "One float",
            "1f in glUniform1f means one float. The methods below send other kinds: "
            "whole numbers, vectors, arrays and matrices."),
    ],
    "lib/plasma.py": [
        Explanation(
            "", "class PlasmaField", "The same plasma in numpy",
            "Calculated by the processor for a small grid, not for every pixel. "
            "Compare it with the fragment shader: the formula is the same."),
        Explanation(
            "PlasmaField.colors_at", "wave =", "The four waves",
            "numpy adds whole tables at once. "
            "The shader has the same four sines, but written for a single pixel."),
        Explanation(
            "PlasmaField.colors_at", "for channel, phase_shift", "Three colours",
            "Red, green and blue one after another. The shader does it in one line with vec3."),
    ],
}
