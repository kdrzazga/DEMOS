from tutorial.explained_code import Explanation

WINTER_EXPLANATIONS = {
    "lesson14_snowman.py": [
        Explanation(
            "SimpleSnowman.__init__", "gluNewQuadric", "gluNewQuadric()",
            "A tool for drawing round shapes: spheres, cylinders and discs. "
            "GLU calculates the vertices and normals for you, which you did by hand in lesson 5.\n"
            "One quadric is enough for all the parts."),
        Explanation(
            "SimpleSnowman.wave", "", "Waving",
            "A sine moves the angle between 5 and 45 degrees. "
            "Only one number changes, the arm follows it."),
        Explanation(
            "SimpleSnowman.draw_balls", "glPushMatrix", "Remember this place",
            "Saves the current position, here the feet of the snowman, before we move up."),
        Explanation(
            "SimpleSnowman.draw_balls", "glTranslatef", "Go up",
            "Moves to the middle of this ball. The height is measured from the feet of the snowman."),
        Explanation(
            "SimpleSnowman.draw_balls", "gluSphere", "gluSphere(quadric, radius, slices, stacks)",
            "Draws a sphere around the current position. "
            "Slices and stacks mean the same as in lesson 5."),
        Explanation(
            "SimpleSnowman.draw_balls", "glPopMatrix", "Back to the feet",
            "Returns to the saved place, so the next height is counted from the feet again.\n"
            "Without push and pop the moves would add up and the snowman would be too tall."),
        Explanation(
            "SimpleSnowman.draw_arm", "glTranslatef", "1. Go to the shoulder",
            "Everything after this line happens around the shoulder. "
            "side is -1 for the left arm and 1 for the right one."),
        Explanation(
            "SimpleSnowman.draw_arm", "glRotatef(side", "2. Turn to the side",
            "A cylinder always grows along z, towards you. "
            "A 90 degree turn around the y axis points it to the left or to the right."),
        Explanation(
            "SimpleSnowman.draw_arm", "glRotatef(-self.arm_lift", "3. Lift the arm",
            "Turns around the shoulder, because we moved there first.\n"
            "The x axis has turned too in step 2, so the same line works for both arms."),
        Explanation(
            "SimpleSnowman.draw_arm", "gluCylinder", "gluCylinder(quadric, base, top, height, slices, stacks)",
            "Two radii: 0.035 at the shoulder and 0.02 at the end, so the stick gets thinner. "
            "With 0.0 at the end it would be a cone."),
        Explanation(
            "SimpleSnowman.draw", "", "Parts inside a whole",
            "The first move places the whole snowman. The parts make their own moves inside it, "
            "each with its own push and pop.\n"
            "Change x and all the parts go together."),
        Explanation(
            "SnowmanScene.__init__", "Snowman(1.1", "The Snowman from lib",
            "x, z, height of the ground and scale. "
            "It has a face, buttons and a hat, and it was used in WinterDemo26.\n"
            "Press Tab to read its code."),
        Explanation(
            "SnowmanScene.enable_lighting", "", "One light for the scene",
            "The lines from lesson 5, but called once for both snowmen.\n"
            "The light is set before any part turns. If it were set inside draw_arm, "
            "it would turn together with the arm."),
    ],
    "lesson15_falling_snow.py": [
        Explanation(
            "", "class FallingSnowScene(SnowmanScene)", "Lesson 14 and more",
            "Inherits both snowmen and the light, and adds the ground and the snow."),
        Explanation(
            "FallingSnowScene.__init__", "bounds =", "The box full of snow",
            "Smallest and biggest x, smallest and biggest z, the ground and the ceiling. "
            "The flakes live only inside this box."),
        Explanation(
            "FallingSnowScene.__init__", "Snow(150", "Snow(count, bounds)",
            "Creates 150 flakes, each with its own random size, speed and swaying. "
            "All of them share one shape and are drawn with one call.\n"
            "Press Tab to see how."),
        Explanation(
            "FallingSnowScene.__init__", "for flake in", "Fit it to a small scene",
            "The flakes were made for a much bigger landscape. "
            "Here we make them smaller and slower, without changing lib."),
        Explanation(
            "FallingSnowScene.update", "self.snow.update", "Move every flake",
            "Each flake falls a little, and one that reaches the ground goes back to the top."),
        Explanation(
            "FallingSnowScene.draw", "self.snow.draw", "Snow comes last",
            "The flakes are blended with what is behind them, so the solid things have to be there first."),
        Explanation(
            "FallingSnowScene.draw", "glDisable", "Clean up after Snow",
            "Snow.draw() ends with the lighting switched on, because the winter demos need it like that. "
            "We switch it off, or the next lines and texts would be drawn with wrong colours."),
    ],
    "lib/winter_demo/snowman.py": [
        Explanation(
            "Snowman.__init__", "self.bottom_radius =", "Everything grows with scale",
            "The sizes are multiplied by scale, and the other parts are measured from these radii. "
            "One number makes a small or a big snowman with the same proportions."),
        Explanation(
            "Snowman.__init__", "gluQuadricNormals", "gluQuadricNormals(quadric, GLU_SMOOTH)",
            "One normal for each vertex, so the balls look smooth. "
            "GLU_FLAT would show separate flat pieces."),
        Explanation(
            "Snowman", "def _balls", "Where the balls are",
            "The height and radius of each ball. "
            "The distance is 72% of both radii, so the balls sink into each other a little."),
        Explanation(
            "Snowman", "def _compile", "Recorded once",
            "The whole snowman goes into one display list. "
            "Moves such as glTranslatef are recorded as well.\n"
            "That is why its arms cannot wave: a recording does not change."),
        Explanation(
            "Snowman._compile", "for center_y, radius", "The balls",
            "The same push, move, draw, pop as in the lesson."),
        Explanation(
            "Snowman._draw_face", "for sign in", "Two eyes, one loop",
            "sign is -1 and then 1, so the same code draws the left and the right eye. "
            "This trick works for arms, ears and wheels too."),
        Explanation(
            "Snowman._draw_face", "for index in", "The smile",
            "Five small balls on a part of a circle. "
            "Cosine gives the place sideways, sine the place up and down."),
        Explanation(
            "Snowman._draw_face", "gluCylinder", "The carrot",
            "A cylinder whose second radius is 0.0 is a cone. "
            "Cylinders grow along z, so the nose points forward without any turning."),
        Explanation(
            "Snowman._draw_arms", "glRotatef(sign", "Turn, then lift",
            "The same two turns as in draw_arm of the lesson."),
        Explanation(
            "Snowman._draw_hat", "glRotatef", "Stand the hat up",
            "Turns the z axis upwards, so the discs lie flat and the cylinder grows up."),
        Explanation(
            "Snowman._draw_hat", "gluDisk(self.quadric, 0.0, self.head_radius * 0.95",
            "gluDisk(quadric, inner, outer, slices, loops)",
            "The brim of the hat: a flat disc. An inner radius above 0.0 would make a hole in it."),
        Explanation(
            "Snowman._draw_hat", "glTranslatef(0.0, 0.0", "Up to the top of the hat",
            "The axes are turned, so moving along z now means going up. "
            "The last disc closes the hat from above."),
        Explanation(
            "Snowman.draw", "if self.display_list is None", "Recorded when first needed",
            "The first draw() makes the recording, every later one only replays it."),
    ],
    "lib/winter_demo/snow.py": [
        Explanation(
            "Snowflake.__init__", "self.fall_speed =", "No two are the same",
            "uniform gives a random number between the two values. "
            "Different sizes, speeds and swaying make the snow look natural."),
        Explanation(
            "Snowflake.update", "self.y -=", "Falling",
            "Speed times time gives the distance for this frame."),
        Explanation(
            "Snowflake.update", "self.x =", "Swaying",
            "A sine moves the flake left and right around its base_x. "
            "sway_phase starts each flake in a different place of the sine."),
        Explanation(
            "Snowflake.update", "if self.y < self.ground_y", "Used again",
            "A flake below the ground goes back to the ceiling, in a new random place.\n"
            "No flake is created or deleted, so 150 are enough for endless snow."),
        Explanation(
            "Snow", "def _build_flake_shape", "The shape of a flake",
            "Six arms around the centre, each with small branches. "
            "It is flat and has a size of 1, every flake gets its real size later."),
        Explanation(
            "Snow._build_flake_shape", "return numpy.array", "One shape for all",
            "Only the points of the lines, without place, size or colour. "
            "These are different for each flake or set before drawing."),
        Explanation(
            "Snow", "def _screen_axes", "Always facing you",
            "Reads how the camera has turned the scene and takes the directions "
            "that point right and up on your screen.\n"
            "A flake built along them never shows you its thin edge. This is called a billboard."),
        Explanation(
            "Snow._flake_vertices", "centers =", "Where the flakes are",
            "Collects the places of all the flakes in one array, so numpy can calculate them together."),
        Explanation(
            "Snow._flake_vertices", "across =", "Spinning",
            "Sine and cosine turn the shape, like glRotatef around z, "
            "so the flake spins like a wheel seen from the front. "
            "Multiplying by the size works like glScalef."),
        Explanation(
            "Snow._flake_vertices", "vertices =", "Put every flake in its place",
            "From the centre of the flake go some way to the right and some way up. "
            "One line of code does it for every point of every flake."),
        Explanation(
            "Snow.draw", "glDisable(GL_LIGHTING)", "No light on the flakes",
            "Lines have no normals here. Without lighting they simply keep their white colour."),
        Explanation(
            "Snow.draw", "glEnable(GL_LINE_SMOOTH)", "glEnable(GL_LINE_SMOOTH)",
            "Softens the jagged edges of the lines. It needs GL_BLEND to work."),
        Explanation(
            "Snow.draw", "vertices =", "Read once per frame",
            "The camera is the same for all the flakes, so its directions are read once. "
            "Reading from the graphics card is slow."),
        Explanation(
            "Snow.draw", "glVertexPointer", "glVertexPointer(size, type, stride, array)",
            "Tells OpenGL where the vertices are: three floats for each, one after another."),
        Explanation(
            "Snow.draw", "glDrawArrays", "All the flakes at once",
            "Draws every line of every flake with one call. "
            "Calling OpenGL for each flake separately would be much slower."),
    ],
}
