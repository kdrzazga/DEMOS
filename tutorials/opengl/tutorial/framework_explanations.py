from tutorial.explained_code import Explanation

FRAMEWORK_EXPLANATIONS = {
    "lesson10_first_demo.py": [
        Explanation(
            "", "import demos_path", "Where is lib?",
            "Adds the DEMOS folder to the places where Python looks for modules, so 'from lib...' works.\n"
            "Only the tutorial needs it. A demo started from the DEMOS folder finds lib by itself."),
        Explanation(
            "", "import PygameDemo", "The base of the demos",
            "PygameDemo owns the window, the main loop and the ESC key. "
            "You write only what is special in your demo.\n"
            "Press Tab to read its code."),
        Explanation(
            "BouncingBallScene.update", "self.time +=", "Time, not frames",
            "The scene counts seconds. The ball jumps at the same speed on a slow and on a fast computer."),
        Explanation(
            "BouncingBallScene.ball_height", "", "The jump",
            "A sine goes smoothly up and down. abs() flips the lower half up, "
            "so the ball bounces off the floor instead of sinking into it."),
        Explanation(
            "BouncingBallScene.draw", "glPushMatrix", "glPushMatrix()",
            "Saves the current position and rotation, so that moving the ball "
            "will not move anything drawn later."),
        Explanation(
            "BouncingBallScene.draw", "glTranslatef", "glTranslatef(x, y, z)",
            "Moves everything that is drawn next. "
            "The ball itself always draws around (0, 0, 0), only its place changes."),
        Explanation(
            "BouncingBallScene.draw", "glPopMatrix", "glPopMatrix()",
            "Goes back to what glPushMatrix saved. Every push needs its pop."),
        Explanation(
            "FirstDemo.__init__", "super().__init__", "Window settings",
            "Size, title and two switches:\n"
            "windowed: a window instead of the full screen\n"
            "triggered: wait on an empty screen until you click, useful for recording a video"),
        Explanation(
            "FirstDemo.setup", "", "setup(): called once",
            "Runs when the window already exists, but before the first frame.\n"
            "Load pictures and create objects here. Doing it in step() would repeat it 60 times a second."),
        Explanation(
            "FirstDemo.setup", "glEnable(GL_DEPTH_TEST)", "glEnable(GL_DEPTH_TEST)",
            "Near things cover far things. Without it whatever is drawn last is on top."),
        Explanation(
            "FirstDemo.setup", "glMatrixMode(GL_PROJECTION)", "glMatrixMode(GL_PROJECTION)",
            "OpenGL has separate matrices. Projection is the lens of the camera, "
            "modelview is the place of the things you draw.\n"
            "This line chooses the lens, because we are going to set it."),
        Explanation(
            "FirstDemo.setup", "gluPerspective", "gluPerspective(angle, aspect, near, far)",
            "The lens: a 45 degree view from top to bottom, the shape of the window, "
            "and the nearest and farthest visible distance.\n"
            "This is what makes distant things smaller."),
        Explanation(
            "FirstDemo.setup", "glMatrixMode(GL_MODELVIEW)", "glMatrixMode(GL_MODELVIEW)",
            "Back to moving things. All later glTranslatef and glRotatef work on this matrix."),
        Explanation(
            "FirstDemo.step", "", "step(): called for every frame",
            "Always the same order: move the scene, clear the screen, place the camera, draw.\n"
            "PygameDemo shows the finished frame when step() ends."),
        Explanation(
            "FirstDemo.step", "delta_seconds", "delta_seconds",
            "How long the last frame took, about 0.016 s at 60 frames per second. PygameDemo measures it."),
        Explanation(
            "FirstDemo.step", "glClear", "glClear(...)",
            "Wipes the previous frame: the colours and the depths. "
            "If you forget the depths, old frames hide the new one."),
        Explanation(
            "FirstDemo.step", "glLoadIdentity", "glLoadIdentity()",
            "Resets the position to the start. "
            "Without it every frame would move the scene another 5.5 units away."),
        Explanation(
            "FirstDemo.step", "glTranslatef", "The camera",
            "OpenGL has no camera to move. The eye stays at (0, 0, 0) and we push the scene 5.5 units away."),
        Explanation(
            "", "FirstDemo(windowed", "Start options",
            "Run this file with w for a window, with t to wait for a click, or with both.\n"
            "Without options it takes the full screen. ESC ends it."),
    ],
    "lesson11_helpers.py": [
        Explanation(
            "", "import compile_display_list", "Helpers from lib",
            "The next three imports are small functions used in most of the demos. "
            "They do what you wrote by hand in lessons 5 and 6.\n"
            "Press Tab to look inside."),
        Explanation(
            "Crate.__init__", "compile_display_list", "One line instead of three",
            "Compare with Ball.compile in lesson 5: glGenLists, glNewList and glEndList are inside.\n"
            "Give it the function without brackets, and then the arguments for it."),
        Explanation(
            "Crate.draw", "", "A lit crate",
            "The same lighting as for the ball in lesson 5. "
            "draw_box already sends the normals, so every side gets its own brightness."),
        Explanation(
            "Crate.draw", "glCallList", "glCallList(number)",
            "Replays the recorded box. The colour is not in the recording, "
            "so it can be different every time."),
        Explanation(
            "Sign.__init__", "image.convert_alpha", "Keep the transparency",
            "Gives every pixel red, green, blue and alpha, as in lesson 6."),
        Explanation(
            "Sign.__init__", "upload_surface", "upload_surface(surface)",
            "Creates a texture, sets the filters and sends the pixels: "
            "most of the constructor from lesson 6 in one call.\n"
            "flipped=True turns the rows over, because OpenGL counts them from the bottom."),
        Explanation(
            "Sign.__init__", "self.top =", "Keep the proportions",
            "Height = width * picture height / picture width. Otherwise the picture would be stretched."),
        Explanation(
            "Sign.draw", "glColor4f", "White and opacity",
            "White leaves the colours of the picture unchanged, alpha fades it in."),
        Explanation(
            "Sign.draw", "draw_textured_rectangle", "draw_textured_rectangle(...)",
            "Left, bottom, right, top. It sends the four corners "
            "together with their places in the picture."),
        Explanation(
            "HelpersScene.draw", "", "Solid first, see-through second",
            "The sign is blended with what is already on the screen, "
            "so the solid crate has to be there first."),
    ],
    "lesson12_orbit_camera.py": [
        Explanation(
            "CrateTownScene.__init__", "OrbitCamera(", "OrbitCamera(yaw, pitch, distance)",
            "A camera that circles around the scene:\n"
            "yaw: the angle around, pitch: how high you look from, distance: how far you are."),
        Explanation(
            "CrateTownScene.__init__", "self.camera.nearest", "Zoom limits",
            "Without limits you could zoom right into the middle of the crates."),
        Explanation(
            "CrateTownScene.__init__", "idle_frames_before_spin", "When nobody touches it",
            "After 180 frames (3 seconds) without dragging the camera starts to turn slowly by itself."),
        Explanation(
            "CrateTownScene.tower", "", "A tower",
            "A Crate from lesson 11 standing on the floor at -1.2. "
            "The two corners are the lowest and the highest point of the box."),
        Explanation(
            "", "class OrbitDemo(DemoViewer)", "DemoViewer",
            "A PygameDemo that always runs in a window and shows the mouse cursor. "
            "Good for small tools and tests."),
        Explanation(
            "OrbitDemo.handle_event", "", "Your own events",
            "PygameDemo takes care of ESC and closing the window. "
            "Other events, such as mouse movement, come here."),
        Explanation(
            "OrbitDemo.handle_event", "self.scene.camera.drag", "Dragging",
            "event.rel is how far the mouse moved since the last event. "
            "The star passes both numbers, x and y, as two arguments."),
        Explanation(
            "OrbitDemo.handle_event", "event.type == MOUSEMOTION", "Only while the button is down",
            "event.buttons holds the left, middle and right button. Number 0 is the left one."),
        Explanation(
            "OrbitDemo.step", "camera.apply", "Place the camera",
            "Replaces glLoadIdentity and glTranslatef from lesson 10. "
            "It must come before drawing, because it moves what is drawn after it."),
    ],
    "lesson13_smooth_movement.py": [
        Explanation(
            "SmoothMovementScene.draw_at", "", "One crate, any place",
            "Save the position, move, draw, go back. "
            "The crate is recorded once around (0, 0, 0) and drawn wherever we need it."),
        Explanation(
            "SmoothMovementScene.draw_race", "race_time =", "Start again and again",
            "% gives the rest of a division. "
            "The time goes from 0 to 3 seconds and jumps back to 0, so the race repeats."),
        Explanation(
            "SmoothMovementScene.draw_race", "progress =", "Progress",
            "The key idea of animation: change time into a number from 0.0 (start) to 1.0 (end).\n"
            "The race lasts 2 of the 3 seconds, so progress goes past 1.0 and has to be limited."),
        Explanation(
            "SmoothMovementScene.draw_race", "linear_position =", "Linear movement",
            "clamp01 only stops progress at 1.0. The speed is the same all the way, "
            "so the start and the stop look hard, like a machine."),
        Explanation(
            "SmoothMovementScene.draw_race", "eased_position =", "Eased movement",
            "The same way and the same time, but ease() bends the progress: slow, fast, slow.\n"
            "One word changed and the movement looks natural."),
        Explanation(
            "SmoothMovementScene.tour_position", "PhaseStepSequencer(", "PhaseStepSequencer(time)",
            "Cuts time into steps that follow one another. "
            "It is created again in every frame with the current time."),
        Explanation(
            "SmoothMovementScene.tour_position", "right =", "The first step",
            "advance(1.5) means: this step lasts 1.5 seconds. "
            "It returns the progress of the step: 0.0 before it, 1.0 after it."),
        Explanation(
            "SmoothMovementScene.tour_position", "up =", "The next step",
            "It starts by itself when the previous step ends. "
            "Change one duration and everything after it moves too."),
        Explanation(
            "SmoothMovementScene.tour_position", "steps.advance(0.5)", "A pause",
            "A step whose progress nobody uses is simply a pause."),
        Explanation(
            "SmoothMovementScene.tour_position", "x =", "Steps into a position",
            "right goes to 1 and takes the crate to the right. "
            "Later left goes to 1 as well, the difference is 0 again and the crate is back."),
        Explanation(
            "", "window.spin_speed", "Stop the turning",
            "The tutorial window turns every scene. Here the view stands still, "
            "so that the two movements are easy to compare."),
    ],
    "lib/pygame_demo.py": [
        Explanation(
            "", "class PygameDemo", "class PygameDemo",
            "The base of the demos made with pygame and OpenGL. "
            "It calls methods that you override: setup, step, handle_event and a few more."),
        Explanation(
            "PygameDemo.__init__", "if self.windowed", "Window or full screen",
            "DOUBLEBUF means two pictures: one is shown while the next one is drawn, so nothing flickers.\n"
            "In full screen the size (0, 0) means: use the resolution of the monitor."),
        Explanation(
            "PygameDemo.__init__", "glViewport", "glViewport(x, y, width, height)",
            "The part of the window OpenGL draws in. Here the whole window, whatever its real size is."),
        Explanation(
            "PygameDemo.__init__", "self.setup()", "Here setup() is called",
            "Once, at the end of the constructor. The window is open, so textures can be created."),
        Explanation(
            "PygameDemo", "def delta_seconds", "delta_seconds",
            "The clock measures the time between frames in milliseconds. Divided by 1000 it gives seconds."),
        Explanation(
            "PygameDemo", "def setup", "For you to override",
            "Empty here. Your demo writes its own setup()."),
        Explanation(
            "PygameDemo", "def step", "For you to override",
            "Empty here. Your demo writes its own step() and draws one frame in it."),
        Explanation(
            "PygameDemo", "def _waiting_to_start", "Starting together with music",
            "Used only when a demo sets synchronized_start. "
            "It holds the picture back until the music really plays, so both start together."),
        Explanation(
            "PygameDemo.run", "while self.running", "The main loop",
            "The heart of every game and demo: events, one frame, show it, wait. "
            "It repeats until ESC or closing the window sets running to False."),
        Explanation(
            "PygameDemo.run", "self.step()", "Here step() is called",
            "Only when the demo is running. While it waits for a click, render_paused() is called instead."),
        Explanation(
            "PygameDemo.run", "pygame.display.flip", "Show the frame",
            "Swaps the two pictures: the finished one goes to the screen."),
        Explanation(
            "PygameDemo.run", "self.clock.tick", "Keep the speed",
            "Waits just enough to have at most fps frames per second, and measures the time of the frame."),
        Explanation(
            "PygameDemo._process_events", "self.handle_event(event)", "The rest is yours",
            "Events that PygameDemo does not use go to your handle_event().\n"
            "In full screen keys are ignored, apart from ESC."),
    ],
    "lib/drawing.py": [
        Explanation(
            "", "def draw_quad", "draw_quad(corner, corner, ...)",
            "The star before corners means: take any number of arguments. "
            "Every four corners make one rectangle."),
        Explanation(
            "draw_textured_quad", "texture_corners =", "Corners of the picture",
            "The u, v pairs from lesson 6. By default the whole picture, from 0.0 to 1.0. "
            "A smaller texture_area shows only a piece of it."),
        Explanation(
            "draw_textured_quad", "for texture_corner, corner", "Two lists in step",
            "zip takes one element from each list at a time: "
            "a place in the picture and a corner in space."),
        Explanation(
            "", "def draw_textured_rectangle", "The one used in this lesson",
            "Calculates the four corners from two of them and passes them to draw_textured_quad."),
        Explanation(
            "draw_box", "faces =", "Six sides of a box",
            "Each side has a normal, the direction it faces, and four corners. "
            "For example (0, 1, 0) is the top, facing up."),
        Explanation(
            "draw_box", "glNormal3f", "One normal per side",
            "Sent once for four corners, so the whole side has one brightness and the edges look sharp.\n"
            "The ball had a normal for each vertex, which made it look smooth."),
    ],
    "lib/texture.py": [
        Explanation(
            "", "def create_texture", "create_texture(...)",
            "An empty texture with its filters set: glGenTextures, glBindTexture "
            "and glTexParameteri from lesson 6."),
        Explanation(
            "create_texture", "if wrap is not None", "What is outside the picture?",
            "Decides what happens when u or v goes outside 0.0 to 1.0.\n"
            "GL_REPEAT repeats the picture like tiles, GL_CLAMP_TO_EDGE stretches its last pixels."),
        Explanation(
            "", "def upload_surface", "upload_surface(...)",
            "Creates the texture and sends the pixels of a pygame surface to it."),
        Explanation(
            "upload_surface", "glTexImage2D", "Sending the pixels",
            "The same call as in lesson 6. *surface.get_size() puts width and height in their places."),
    ],
    "lib/display_list.py": [
        Explanation(
            "", "def new_display_list", "Made for 'with'",
            "@contextmanager lets you write: with new_display_list() as number.\n"
            "Everything drawn inside the with block is recorded."),
        Explanation(
            "new_display_list", "yield", "The middle of the with block",
            "Here your own drawing runs. When it ends, the code continues below."),
        Explanation(
            "new_display_list", "glEndList", "Always closed",
            "finally runs even when the drawing fails, so the recording is never left open."),
        Explanation(
            "compile_display_list", "draw(*arguments)", "Your function is called here",
            "With draw_box this becomes draw_box(min_corner, max_corner), and the box is recorded."),
    ],
    "lib/orbit_camera.py": [
        Explanation(
            "OrbitCamera", "def drag", "Mouse pixels into degrees",
            "Moving the mouse sideways changes yaw, up and down changes pitch.\n"
            "min and max stop pitch at its limits, so you cannot turn the scene upside down."),
        Explanation(
            "OrbitCamera", "def zoom", "Multiply, do not add",
            "Each wheel step makes the distance 10% smaller. "
            "The zoom feels the same from near and from far."),
        Explanation(
            "OrbitCamera", "def spin_when_idle", "Turning by itself",
            "Counts the frames since the last drag and starts to turn when there are enough of them."),
        Explanation(
            "OrbitCamera", "def apply", "The order matters",
            "OpenGL applies these commands to the scene from the last one to the first: "
            "move the target to the centre, turn by yaw, tilt by pitch, push away.\n"
            "If you pushed first and turned later, the scene would fly around you "
            "instead of turning in place."),
        Explanation(
            "OrbitCamera.apply", "glTranslatef(0.0, 0.0, -self.distance)", "Push the scene away",
            "Written first, so it works last: the scene is already turned when it moves away."),
        Explanation(
            "OrbitCamera.apply", "glRotatef(self.pitch_degrees", "glRotatef(angle, x, y, z)",
            "Turns by an angle in degrees around an axis. (1, 0, 0) is the x axis, "
            "like nodding your head."),
        Explanation(
            "OrbitCamera.apply", "glRotatef(self.yaw_degrees", "Turn around the y axis",
            "(0, 1, 0) is the vertical axis, so the scene turns like a carousel."),
        Explanation(
            "OrbitCamera.apply", "self.target", "What to look at",
            "Moves the chosen point to the centre, and everything turns around it."),
    ],
    "lib/demo_viewer.py": [
        Explanation(
            "DemoViewer.__init__", "super().__init__", "Always in a window",
            "windowed=True is fixed here, so you give only the size and the title."),
        Explanation(
            "DemoViewer.__init__", "set_visible", "Show the cursor",
            "PygameDemo hides the mouse, because a demo is only watched. A viewer needs it back."),
        Explanation(
            "DemoViewer", "def handle_event", "Keys made simple",
            "Passes key presses to on_key(). "
            "Lesson 12 calls it with super() and then adds the mouse."),
    ],
    "lib/easing.py": [
        Explanation(
            "", "def clamp01", "clamp01(value)",
            "Keeps a number between 0.0 and 1.0: smaller becomes 0.0, bigger becomes 1.0."),
        Explanation(
            "", "def smooth_curve", "The S curve",
            "3p² - 2p³. It starts at 0 and ends at 1, but is flat at both ends, "
            "and flat means slow."),
        Explanation(
            "", "def ease(progress)", "ease(progress)",
            "The clamp and the S curve together. This is the one you will use most often."),
        Explanation(
            "", "def ease_in_cubic", "Slow start only",
            "Starts gently and ends at full speed, like something falling."),
        Explanation(
            "", "def ease_out_cubic", "Slow end only",
            "Starts at full speed and brakes gently, like something arriving."),
        Explanation(
            "", "def mix", "mix(start, end, amount)",
            "A point between two points: 0.0 gives start, 1.0 gives end, 0.5 the middle.\n"
            "It works for positions and also for colours."),
    ],
    "lib/demo_phases.py": [
        Explanation(
            "PhaseStepSequencer", "def advance", "advance(duration)",
            "Returns the progress of this step and moves the start of the next one "
            "by the duration."),
        Explanation(
            "PhaseStepSequencer.advance", "progress =", "Before, during, after",
            "The time since the start of the step divided by its duration. "
            "clamp keeps 0.0 before the step and 1.0 after it."),
        Explanation(
            "PhaseStepSequencer.advance", "self.start +=", "The next step starts here",
            "This one line puts the steps one after another."),
        Explanation(
            "PhaseStepSequencer", "def finished", "Is it over?",
            "True when the time has passed the end of the last step."),
    ],
}
