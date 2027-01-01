from tutorial.explained_code import Explanation

EXPLANATIONS = {
    "lesson1_pixel.py": [
        Explanation(
            "", "from OpenGL.GL import *", "PyOpenGL",
            "Brings in every OpenGL function (gl...) and constant (GL_...).\n"
            "This tutorial uses the classic OpenGL, where you send points one by one. "
            "It is the easiest way to start, no shaders needed."),
        Explanation(
            "Point.draw", "glPointSize", "glPointSize(size)",
            "Sets how many screen pixels wide a point is. The default is 1, which is hard to see.\n"
            "It must be called before glBegin, not between glBegin and glEnd."),
        Explanation(
            "Point.draw", "glBegin(GL_POINTS)", "glBegin(GL_POINTS)",
            "Starts drawing. The constant says what OpenGL should make of the vertices that follow. "
            "GL_POINTS: every vertex becomes a separate dot."),
        Explanation(
            "Point.draw", "glColor3f", "glColor3f(red, green, blue)",
            "Chooses the current colour, each channel from 0.0 to 1.0.\n"
            "OpenGL remembers it: every later vertex gets this colour until you change it. "
            "That is why the colour goes before the vertex."),
        Explanation(
            "Point.draw", "glVertex3f", "glVertex3f(x, y, z)",
            "Sends one vertex, a position in 3D space.\n"
            "x goes right, y goes up, z goes towards you. (0, 0, 0) is the middle of the scene."),
        Explanation(
            "Point.draw", "glEnd()", "glEnd()",
            "Ends the list of vertices opened by glBegin. Every glBegin needs its glEnd."),
        Explanation(
            "PixelScene.update", "hsv_to_rgb", "Rainbow colours",
            "Hue is a position on the colour wheel, from 0.0 to 1.0. "
            "Moving the hue a little every frame and converting it to red, green and blue "
            "walks through all the colours of the rainbow."),
        Explanation(
            "", "TutorialWindow(", "Run this lesson alone",
            "Every lesson is also a normal program.\n"
            "TutorialWindow (tutorial_window.py) opens a pygame window with OpenGL, sets up the camera, "
            "then calls update() and draw() of the scene in every frame."),
    ],
    "lesson2_line.py": [
        Explanation(
            "Line.draw", "glLineWidth", "glLineWidth(width)",
            "Sets the thickness of lines in screen pixels. "
            "Like glPointSize, it must be called before glBegin."),
        Explanation(
            "Line.draw", "glBegin(GL_LINES)", "glBegin(GL_LINES)",
            "GL_LINES takes the vertices in pairs: every two vertices make one separate line."),
        Explanation(
            "Line.draw", "glColor3f(*self.start.color)", "Colour of the first end",
            "The current colour for the next vertex, the start of the line."),
        Explanation(
            "Line.draw", "glColor3f(*self.end.color)", "Colour of the second end",
            "The two ends have different colours, so OpenGL blends them smoothly along the line. "
            "This is called interpolation and it works for triangles too."),
        Explanation(
            "Line.draw", "glVertex3f(*self.end.position)", "The second vertex",
            "The pair is complete, so the line can be drawn.\n"
            "The star unpacks the tuple: glVertex3f(*(x, y, z)) means glVertex3f(x, y, z)."),
        Explanation(
            "LineScene.__init__", "self.point_a =", "A point in 3D",
            "Position x, y, z and then a colour. The third number, z, is the depth: "
            "it makes this a line in space, not on a flat sheet."),
    ],
    "lesson3_triangle.py": [
        Explanation(
            "Triangle.draw_face", "", "A see-through triangle",
            "The order is: turn blending on, stop writing depth, send three vertices, "
            "then put both settings back.\n"
            "OpenGL remembers every setting, so clean up after yourself or the next object "
            "will be see-through as well."),
        Explanation(
            "Triangle.draw_face", "glEnable(GL_BLEND)", "glEnable(GL_BLEND)",
            "Turns on blending. With it on, OpenGL does not overwrite the pixel already on screen. "
            "It mixes the new colour with what is there, so the face of the triangle can be see-through."),
        Explanation(
            "Triangle.draw_face", "glBlendFunc", "glBlendFunc(source, destination)",
            "The recipe for mixing:\n"
            "result = new colour * alpha + old colour * (1 - alpha)\n"
            "With alpha 0.35 the pixel is 35% triangle and 65% what was behind it. "
            "This pair is the standard choice for transparency."),
        Explanation(
            "Triangle.draw_face", "glDepthMask(GL_FALSE)", "glDepthMask(GL_FALSE)",
            "The depth buffer stores how far each drawn pixel is, so near things hide far things.\n"
            "A see-through face should not hide what is behind it, "
            "so we stop writing its depth. Depth is still checked, only not saved."),
        Explanation(
            "Triangle.draw_face", "glBegin(GL_TRIANGLES)", "glBegin(GL_TRIANGLES)",
            "GL_TRIANGLES takes the vertices in threes: every three make one filled triangle.\n"
            "The triangle is the basic brick of 3D graphics. Every bigger shape is built from it."),
        Explanation(
            "Triangle.draw_face", "glColor4f", "glColor4f(red, green, blue, alpha)",
            "Like glColor3f with a fourth number, alpha: 0.0 is invisible, 1.0 is solid.\n"
            "Alpha works only while GL_BLEND is enabled."),
        Explanation(
            "Triangle.draw_face", "glVertex3f", "glVertex3f(x, y, z)",
            "Sends one corner. The loop runs three times, which gives one triangle.\n"
            "Each corner has its own colour, so the colours blend across the face."),
        Explanation(
            "Triangle.draw_face", "glEnd()", "glEnd()",
            "Ends the list of vertices opened by glBegin."),
        Explanation(
            "Triangle.draw_face", "glDepthMask(GL_TRUE)", "glDepthMask(GL_TRUE)",
            "Writing depth is back on. Without this line solid objects drawn later "
            "would stop hiding each other, and even glClear could not clear the depth buffer."),
        Explanation(
            "Triangle.draw_face", "glDisable(GL_BLEND)", "glDisable(GL_BLEND)",
            "Turns blending off, so the next objects are solid again."),
        Explanation(
            "Triangle.draw", "", "Face, then edges, then corners",
            "The face goes first, and the lines and points from lessons 1 and 2 are drawn after it, "
            "so they stay sharp and are not tinted by the see-through face."),
    ],
    "lesson4_trihedron.py": [
        Explanation(
            "Trihedron.__init__", "self.faces", "Four faces",
            "The base is the triangle from lesson 3. Each side face takes one edge of the base "
            "and joins it with the apex.\n"
            "No new OpenGL here: a solid is only triangles that share corners."),
        Explanation(
            "Trihedron.__init__", "self.edges", "Six edges",
            "Three edges come from the base, three new ones run from its corners up to the apex."),
        Explanation(
            "Trihedron.draw", "", "Draw order matters",
            "First all see-through faces, then the solid edges and corners.\n"
            "The faces do not write depth (glDepthMask), so you can see every edge through them."),
        Explanation(
            "TrihedronScene.__init__", "apex = Point", "The fourth point",
            "Three points always lie on one flat plane. "
            "A fourth point above that plane is what makes a solid."),
    ],
    "lesson5_ball.py": [
        Explanation(
            "Ball.__init__", "self.slices", "Slices",
            "How many parts the ball has around, like the segments of an orange. "
            "More slices give a rounder ball and more vertices."),
        Explanation(
            "Ball.__init__", "self.stacks", "Stacks",
            "How many horizontal bands the ball has from the bottom pole to the top pole."),
        Explanation(
            "Ball.__init__", "self.light_position", "Direction of the light",
            "x, y, z and a fourth number, w.\n"
            "w = 0.0: the light is infinitely far away, like the sun, and x, y, z say where it comes from.\n"
            "w = 1.0: a lamp standing exactly at x, y, z."),
        Explanation(
            "Ball.__init__", "self.ambient_light", "Ambient light",
            "Weak light that comes from everywhere. It keeps the dark side of the ball from being black."),
        Explanation(
            "Ball.direction", "", "From a grid to a sphere",
            "Changes a place on the grid into a direction from the centre of the ball, as on a globe:\n"
            "longitude is the angle around, latitude is the angle from the bottom pole to the top pole.\n"
            "The result always has length 1."),
        Explanation(
            "Ball.emit_vertex", "glNormal3f", "glNormal3f(x, y, z)",
            "The normal says which way the surface faces at this vertex. "
            "Lighting compares it with the direction of the light: facing the light is bright, "
            "facing away is dark.\n"
            "On a ball the normal is simply the direction from the centre."),
        Explanation(
            "Ball.emit_vertex", "glVertex3f", "The vertex itself",
            "Direction times radius gives a point on the surface.\n"
            "The normal was sent earlier because glVertex3f takes the current normal and colour with it."),
        Explanation(
            "Ball.draw_strip", "glBegin(GL_TRIANGLE_STRIP)", "glBegin(GL_TRIANGLE_STRIP)",
            "A ribbon of triangles: after the first two, every new vertex makes a triangle "
            "with the two before it.\n"
            "The vertices go zigzag: upper ring, lower ring, upper ring... One strip is one band of the ball."),
        Explanation(
            "Ball.draw_strip", "for slice_index", "Why slices + 1?",
            "The last step returns to the first place on the ring and closes the band. "
            "Without + 1 there would be a gap."),
        Explanation(
            "Ball.compile", "", "Display list",
            "The ball has over a thousand vertices, and sending them from Python in every frame is slow.\n"
            "A display list records the commands once. Later one call replays them all."),
        Explanation(
            "Ball.compile", "glGenLists", "glGenLists(1)",
            "Asks OpenGL for one free display list number."),
        Explanation(
            "Ball.compile", "glNewList", "glNewList(number, GL_COMPILE)",
            "Starts recording. GL_COMPILE means: only record now, do not draw yet."),
        Explanation(
            "Ball.compile", "glEndList", "glEndList()",
            "Stops recording. The ball is ready to be replayed with glCallList."),
        Explanation(
            "Ball.enable_lighting", "", "Turning on the light",
            "Lighting is off by default, and then every vertex shows its plain glColor. "
            "A ball without light looks like a flat disc.\n"
            "Three switches and two light settings are enough to make it look round."),
        Explanation(
            "Ball.enable_lighting", "glEnable(GL_LIGHTING)", "glEnable(GL_LIGHTING)",
            "The main switch. From now on OpenGL calculates the brightness of every vertex "
            "from its normal and the lights."),
        Explanation(
            "Ball.enable_lighting", "glEnable(GL_LIGHT0)", "glEnable(GL_LIGHT0)",
            "Turns on one lamp. OpenGL has at least eight, GL_LIGHT0 to GL_LIGHT7. "
            "GL_LIGHT0 already shines white, the others start black."),
        Explanation(
            "Ball.enable_lighting", "glEnable(GL_COLOR_MATERIAL)", "glEnable(GL_COLOR_MATERIAL)",
            "With lighting on, OpenGL ignores glColor and uses a separate material colour, grey by default.\n"
            "This switch makes the material follow glColor, so the ball keeps its orange colour."),
        Explanation(
            "Ball.enable_lighting", "GL_POSITION", "glLightfv(..., GL_POSITION, ...)",
            "Sets where the light comes from. fv means: a vector (tuple) of floats.\n"
            "The position goes through the current camera and rotation. The scene is already turned here, "
            "so this light turns together with the ball."),
        Explanation(
            "Ball.enable_lighting", "GL_AMBIENT", "glLightfv(..., GL_AMBIENT, ...)",
            "Sets the weak light from everywhere: red, green, blue, alpha. "
            "There is a little more blue here, which gives cool shadows."),
        Explanation(
            "Ball.disable_lighting", "glDisable", "glDisable(GL_LIGHTING)",
            "The light is off again. Lines and points have no normals, "
            "so with lighting on their colours would come out wrong."),
        Explanation(
            "Ball.draw", "glCallList", "glCallList(number)",
            "Replays the whole recorded ball with a single call."),
    ],
    "lesson6_picture.py": [
        Explanation(
            "Picture.__init__", "", "From a file to a texture",
            "A texture is a picture kept in the memory of the graphics card.\n"
            "Load the file, turn it into bytes, create a texture, choose its filters, upload the bytes."),
        Explanation(
            "Picture.__init__", "pygame.image.load", "Loading the picture",
            "pygame reads the file. convert_alpha() keeps transparency, "
            "so every pixel has red, green, blue and alpha."),
        Explanation(
            "Picture.__init__", "pygame.image.tobytes", "Pixels as raw bytes",
            "OpenGL does not know pygame surfaces, it wants plain bytes: 4 per pixel for RGBA.\n"
            "The last True flips the picture. pygame counts rows from the top, OpenGL from the bottom."),
        Explanation(
            "Picture.__init__", "glGenTextures", "glGenTextures(1)",
            "Asks OpenGL for one free texture number. It is only a name, there is no picture in it yet."),
        Explanation(
            "Picture.__init__", "glBindTexture", "glBindTexture(GL_TEXTURE_2D, number)",
            "Makes this texture the current one. "
            "All the texture commands below work on the texture that is bound now."),
        Explanation(
            "Picture.__init__", "GL_TEXTURE_MIN_FILTER", "Filter for shrinking",
            "What to do when the picture is smaller on screen than in the file. "
            "GL_LINEAR averages neighbouring pixels.\n"
            "Do not skip this line! The default filter needs mipmaps (smaller copies of the picture). "
            "We have none, so the picture would not show at all, only a white rectangle."),
        Explanation(
            "Picture.__init__", "GL_TEXTURE_MAG_FILTER", "Filter for enlarging",
            "What to do when the picture is bigger on screen than in the file.\n"
            "GL_LINEAR gives smooth, slightly blurred pixels. "
            "GL_NEAREST gives sharp squares, good for pixel art."),
        Explanation(
            "Picture.__init__", "glPixelStorei", "glPixelStorei(GL_UNPACK_ALIGNMENT, 1)",
            "Says that rows of pixels lie one after another with no padding. "
            "By default OpenGL expects each row to start at a multiple of 4 bytes.\n"
            "RGBA rows always fit, but RGB rows often do not, and then the picture comes out slanted. "
            "Setting 1 is a safe habit."),
        Explanation(
            "Picture.__init__", "glTexImage2D", "glTexImage2D(...)",
            "Uploads the pixels to the graphics card. The arguments in order:\n"
            "- GL_TEXTURE_2D: a flat picture\n"
            "- 0: the full-size level, not a mipmap\n"
            "- GL_RGBA: how the card stores it\n"
            "- width, height\n"
            "- 0: border, always 0\n"
            "- GL_RGBA, GL_UNSIGNED_BYTE: what our bytes look like\n"
            "- pixels: the bytes"),
        Explanation(
            "Picture.bind", "", "Use this picture",
            "GL_TEXTURE_2D turns texturing on, glBindTexture chooses the picture. "
            "Everything drawn from now on is covered with it."),
        Explanation(
            "Picture.unbind", "", "Stop using pictures",
            "Turns texturing off. Otherwise the next lines and points would be painted "
            "with a piece of the picture."),
        Explanation(
            "FlatPicture.corners", "return", "u, v, x, y, z",
            "u, v is a place in the picture, from 0.0 to 1.0: (0, 0) is the bottom left, (1, 1) the top right.\n"
            "x, y, z is the place in space where that corner of the picture goes."),
        Explanation(
            "FlatPicture.draw", "glColor4f", "Why white?",
            "The texture is multiplied by the current colour. White (1, 1, 1) leaves it unchanged, "
            "red would tint it red.\n"
            "The alpha fades the whole picture in and out."),
        Explanation(
            "FlatPicture.draw", "glBegin(GL_QUADS)", "glBegin(GL_QUADS)",
            "Every four vertices make one rectangle. "
            "Give the corners in order around the edge, not zigzag."),
        Explanation(
            "FlatPicture.draw", "glTexCoord2f", "glTexCoord2f(u, v)",
            "Pins a place in the picture to the next vertex. "
            "OpenGL stretches the picture between the pinned corners.\n"
            "Like glColor, it must come before glVertex3f."),
    ],
    "lesson7_picture_ball.py": [
        Explanation(
            "TexturedBall", "", "Ball + picture",
            "Inherits everything from the Ball of lesson 5 and adds one thing: "
            "a place in the picture for every vertex."),
        Explanation(
            "TexturedBall.__init__", "super().__init__", "A white ball",
            "The picture is multiplied by the colour of the ball. "
            "White keeps the original colours of the picture."),
        Explanation(
            "TexturedBall.emit_vertex", "glTexCoord2f", "Wrapping the picture",
            "u goes from 0 to 1 around the ball, v from 0 to 1 from the bottom to the top. "
            "It is the same idea as a map of the world on a globe.\n"
            "Near the poles the picture is squeezed."),
        Explanation(
            "TexturedBall.emit_vertex", "super().emit_vertex", "Then the old vertex",
            "The Ball sends its normal and vertex as before. "
            "The vertex takes the texture coordinate set just above."),
        Explanation(
            "TexturedBall.draw", "", "Bind, draw, unbind",
            "The picture has to be bound while the ball is drawn. "
            "Lighting still works, so the picture gets its bright and dark side."),
    ],
    "lesson8_mesh.py": [
        Explanation(
            "MeshSurface.height", "", "A hook for later",
            "The height of the surface at x, z. Here it is flat.\n"
            "Lesson 9 overrides this method and gets a moving sea."),
        Explanation(
            "MeshSurface.grid_positions", "", "The grid of points",
            "Builds rows of (x, y, z) points: x and z are spread evenly, y comes from height().\n"
            "20 divisions need 21 points in each direction, hence divisions + 1."),
        Explanation(
            "MeshSurface.draw_line_strip", "glBegin(GL_LINE_STRIP)", "glBegin(GL_LINE_STRIP)",
            "One connected line through all the vertices. "
            "With GL_LINES every inner vertex would have to be sent twice."),
        Explanation(
            "MeshSurface.draw_fill", "", "Covering the mesh",
            "The same three steps as the see-through triangle in lesson 3, "
            "but with a strip of triangles for each row of the grid."),
        Explanation(
            "MeshSurface.draw_fill", "glDepthMask(GL_FALSE)", "Do not write depth",
            "The surface is see-through, so it must not hide anything drawn after it."),
        Explanation(
            "MeshSurface.draw_fill", "glBegin(GL_TRIANGLE_STRIP)", "One strip per row",
            "The strip zigzags between two neighbouring rows of points, "
            "just like one band of the ball in lesson 5."),
        Explanation(
            "MeshSurface.draw_fill", "for strip_row", "The zigzag",
            "For every column it sends a point from the next row and then one from this row. "
            "Each new pair adds two triangles, one square of the grid."),
        Explanation(
            "MeshSurface.draw", "", "Lines first, cover second",
            "The fill is blended over the lines. At 15% alpha the lines show through it."),
    ],
    "lesson9_sea.py": [
        Explanation(
            "Wave.__init__", "self.wave_number", "Wave number",
            "A sine repeats every 2 * pi. Dividing by the length makes it repeat "
            "exactly once per wave length."),
        Explanation(
            "Wave.__init__", "self.direction", "Heading of the wave",
            "Cosine and sine turn an angle into an arrow of length 1 on the x, z plane."),
        Explanation(
            "Wave.height", "", "One travelling wave",
            "Measures how far the point lies along the direction of the wave, "
            "moves that distance back with time, and takes the sine.\n"
            "The points only go up and down. It is the shape that travels."),
        Explanation(
            "Wave.height", "travelled =", "This makes it move",
            "Subtracting speed * time slides the whole wave forward. "
            "Without it the sea would be frozen."),
        Explanation(
            "SeaSurface.__init__", "self.waves", "Three waves mixed",
            "Amplitude, length, heading in degrees, speed. One sine looks artificial. "
            "A big one plus smaller ones in other directions looks like water."),
        Explanation(
            "SeaSurface.height", "", "The heart of the sea",
            "Overrides height() from lesson 8. The heights of all the waves are simply added.\n"
            "The mesh code stays the same, it just asks for a new height in every frame."),
        Explanation(
            "SeaSurface.foam_at", "", "How much foam?",
            "0.0 in a valley, 1.0 on a crest. min and max keep the value in that range.\n"
            "Squaring it leaves the foam only near the tops."),
        Explanation(
            "SeaSurface.fill_color_at", "", "Whiter crests",
            "Mixes the blue of the water with the white of the foam: start + (end - start) * amount.\n"
            "Alpha is mixed the same way, so the crests are less see-through."),
        Explanation(
            "SeaSurface.draw", "positions =", "New points every frame",
            "Unlike the ball, the sea changes shape all the time, so a display list would not help. "
            "The points are calculated again in every frame."),
        Explanation(
            "SeaScene.update", "", "Time",
            "seconds is the time since the last frame. "
            "Adding it up gives the same speed on a slow and on a fast computer."),
    ],
}
