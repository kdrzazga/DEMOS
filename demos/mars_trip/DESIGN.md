# Mars Trip - design

A demoscene-style effects demo. Every place on Mars is an excuse for one effect.

Status: eleven Blender models and a viewer exist, no effects yet. The plan is a proposal until the music is chosen.
The places, coordinates and fact sources are in `resources/sites.txt`.

## In short

- **Length:** just under 4 minutes, 11 parts, cut to the music.
- **Text:** title, greetings, credits. No lecturers.
- **Colours:** black, rust and orange, then a sudden change to cold cyan at the ice.
- **Heart of the demo:** the bouncing ball, the tyre-track greetings and the CO2 jets. They belong only to Mars.

## Running order

| # | Time | Place | Effect | Energy |
|---|---|---|---|---|
| 1 | 0:00 - 0:15 | Mars 3 | Dying signal | silence |
| 2 | 0:15 - 0:32 | Perseverance | Parachute rotozoomer | rising |
| 3 | 0:32 - 0:52 | Pathfinder | **Bouncing ball** | high |
| 4 | 0:52 - 1:08 | Face on Mars | Dot morph | medium |
| 5 | 1:08 - 1:32 | Valles Marineris | Voxel canyon flight | highest of the first half |
| 6 | 1:32 - 1:50 | Arsia Mons | Tunnel | high |
| 7 | 1:50 - 2:04 | Olympus Mons | Endless zoom-out | medium |
| 8 | 2:04 - 2:18 | Hellas | Plasma dust storm | drums drop out |
| 9 | 2:18 - 2:48 | Curiosity, Gale | **Tyre-track greetings** | steady |
| 10 | 2:48 - 3:10 | Korolev | Ice mirror | quiet |
| 11 | 3:10 - 3:45 | South pole | **CO2 jets** | everything |
| | 3:45 - 3:55 | Evening sky | Small blue dot: Earth | silence |

The times are a guess. The music decides them.

## The parts

### 1. Dying signal
- **We see:** noise. A grey picture builds line by line, like an old loader. After 70 lines it stops, tears and dies.
- **How:** a small texture filled row by row, with noise and horizontal shifts.
- **Goes on to:** black. The first beat comes out of the silence.
- **True story:** Mars 3 made the first soft landing in 1971 and sent only part of one grey picture.

### 2. Parachute rotozoomer
- **We see:** a huge orange and white parachute opens, turns, zooms and fills the screen.
- **How:** one shader on a full-screen rectangle. The rings are binary code with our own message.
- **Goes on to:** the lines are cut and the ball falls.
- **True story:** the real parachute hid the words "Dare mighty things" in the same way.

### 3. Bouncing ball
- **We see:** the airbag ball hits the red desert on the beat, each jump lower. In the air it turns into the red and
  white Amiga ball and back.
- **How:** bounce times come from the beat list, and the height follows from them. Two ball textures crossfade.
- **Goes on to:** the ball rolls to a stop beside a hill made of dots.
- **True story:** Pathfinder bounced at least 15 times, up to 15 m high.

### 4. Dot morph
- **We see:** a hill, a face, our logo, a hill again.
- **How:** one buffer of points with several target shapes, blended in the vertex shader.
- **Goes on to:** the dots blow away over the edge of the canyon.
- **True story:** the "face" photographed in 1976 was an ordinary hill.

### 5. Voxel canyon flight
- **We see:** low, fast flight in the style of the 1990s, with sharp turns on the beat.
- **How:** a generated height map, drawn in a shader with deliberately coarse columns.
- **Goes on to:** the canyon floor climbs the side of a volcano.

### 6. Tunnel
- **We see:** a black pit, the fall, rings of rock rushing past, a small light at the end.
- **How:** textured tube with fog, bending with the music.
- **Goes on to:** the light grows and becomes the sky.
- **True story:** Arsia Mons has seven dark pits that may lead to caves.

### 7. Endless zoom-out
- **We see:** the camera leaves Olympus Mons, but the mountain never gets smaller than the screen.
- **How:** repeated layers of contour lines that scale and fade. Their height follows the music.
- **Goes on to:** the lowest contour lines turn into dust.

### 8. Plasma dust storm
- **We see:** brown, orange and black plasma covers everything, with lightning inside.
- **How:** plasma with a rust-coloured palette, and two particle layers in front.
- **Goes on to:** the storm blows off and leaves smooth, empty sand.

### 9. Tyre-track greetings
- **We see:** a rover drives over the clean sand, and its wheels print the greetings. Morse code runs between the names.
- **How:** the text is drawn into a height texture as the wheels pass. Low sunlight makes the prints readable.
- **Goes on to:** the last track ends at the edge of a crater, and the sand turns to ice.
- **True story:** Curiosity's wheels print J P L in Morse code.

### 10. Ice mirror
- **We see:** the colour changes at once to cyan. Chrome balls skate on a round lake of ice under the stars.
- **How:** the scene drawn a second time upside down below the ice, and a cube map for the chrome.
- **Goes on to:** the first crack runs across the ice.
- **True story:** Korolev crater holds water ice up to 1.8 km thick all year round.

### 11. CO2 jets
- **We see:** cracks grow like spiders. Jets of gas and black dust shoot up on every beat, row behind row.
- **How:** branching cracks generated in advance and revealed over time. Particles move in the shader, started by the
  beat list.
- **Ends with:** everything falls slowly, and one blue dot stands in the evening sky.
- **True story:** in spring the sun heats the dry ice from below, and gas bursts out and leaves spider patterns.

## Rules

- One strong idea per part. If it is boring after 10 seconds, make it shorter, not richer.
- Each part flows into the next. Black only after part 1 and at the very end.
- Cyan only in parts 10 and 11. Blue only for Earth.
- Everything follows a list of beat times, not the frame rate.
- It must run on any machine.

## What the repo already has

| File | For part | Note |
|---|---|---|
| `lib/amiga/amiga_ball.py` | 3 | `AmigaBall`, should work as it is |
| `lib/tunnel.py` | 6 | `OpenGlTunnel` needs rock walls. The module also imports arcade |
| `lib/plasma.py` | 8 | `PlasmaField` has rainbow colours and needs a rust palette |
| `lib/particles.py` | 8 | dust layers; the jets need their own shader |
| `lib/shader.py` | most | shader loading |
| `demos/WinterDemo28/surroundings_mirror.py` | 10 | live reflections for the chrome balls |
| `demos/wars/falling_dead.py` | 11 | pattern for thousands of particles moved by the shader |

New: dying signal, rotozoomer, dot morph, voxel canyon, zoom-out, tyre tracks, ice floor, cracks.
Shared files stay unchanged. Changes for this demo go into `demos/mars_trip`.

## Models

One model per place, built after the pictures in `resources`. No picture is used as a texture.

| Key | Model | Shows |
|---|---|---|
| 1 | `terra_sirenum` | big crater with dark dust, its neighbours, rugged ground |
| 2 | `chryse_planitia` | fresh crater, dune channel, rocks, Pathfinder lander, Sojourner rover beside the rock Yogi |
| 3 | `ares_vallis` | main valley with streamlined islands, side valley, craters, field of small hills |
| 4 | `gusev` | flat crater with Spirit (zoom in), a dark streak, the valley that runs into it, craters, a volcano in the corner |
| 5 | `meridiani` | pale crater with a dark floor, layered hills, ring crater, Opportunity with a rock (zoom in) |
| 6 | `gale` | crater with Mount Sharp in the middle, dark sand around it, Curiosity with rocks at the foot of the mountain (zoom in) |
| 7 | `jezero` | crater with two river valleys and a delta, Jezero Mons, Perseverance, Ingenuity and pale flat rocks near the delta (zoom in) |
| 8 | `utopia` | raised crater, bright crescent dunes, rippled crater, Zhurong and its lander with ramps |
| 9 | `olympus_mons` | huge shield volcano with a cliff around it, dark summit, four nested craters |
| 0 | `arsia_mons` | place 10: broad volcano with one wide crater, broken flanks and seven dark pits |
| - | `valles_marineris` | place 11: wide canyon basin with its branches, gullied walls, rough floor, a separate small canyon |

- Spirit landed in Gusev in 2004, Curiosity in Gale in 2012. Spirit uses the Opportunity model, because the two were twins.
  Curiosity shares its body with Perseverance; its wheels, arm and antenna follow the three `curiosity` pictures.
- Top left: a ruler and the size of the area. The ruler fits the middle of the model and changes with the zoom.
  The scales are in `place_scales.py`, in metres per model unit. Each one follows the main feature of the place:
  Gusev 166 km, Gale 154 km, Meridiani crater about 50 km, Jezero 45 km, Terra Sirenum crater about 70 km, Olympus Mons
  600 km, Arsia Mons 450 km with a crater of 120 km. Chryse and Utopia follow the real size of their rovers, in metres.
  Ares Vallis and Valles Marineris are estimates.
- In models 4 to 7 the rovers have their true size. In the whole view a rover is a dot of 2 pixels. The wheel zooms to it,
  about 40 steps, down to 2.5 m. The rover, its rocks and its tracks are a second model of 30 x 30 m in metres
  (`gusev_site`, `meridiani_site`, `gale_site`, `jezero_site`), built in `blender/landing_site.py` and set into the landscape by
  `landing_site.py`. Its place in the landscape is in `landing_places.py`.
- In models 2 and 8 everything stands on a small area in metres. The craters there are much smaller than the real ones.
- The Pathfinder landed in Ares Vallis. It is in model 2 because the picture numbered 2 shows it.
- All colours are in `globals.py`, class `Constants`. After changing one, run `build_models.py -- --replace` and then
  `export_models.py` in Blender. `SKY`, `SUNLIGHT` and `SHADOW_LIGHT` only need a viewer restart.
- In models 2 and 4 to 8 the keys W and S drive the rover forward and backward, without turning. It stops at rocks,
  other machines, steep ground and the edge. The code is in `rover_drive.py`, the start places are in `rover_starts.py`.
  Stones lower than half a wheel's radius do not stop it.
- The wheels are separate parts (`rover_wheel_0` to `rover_wheel_5`) and roll with the distance driven.
- In model 7 Space starts Ingenuity: it climbs, flies one circle and lands on the same spot, about 21 seconds.
  The code is in `helicopter_flight.py`. The rotors are the parts `helicopter_rotor_lower` and `helicopter_rotor_upper`.
- Viewer: `model_viewer.py`. The scripts are in `blender`, the `.blend` and `.npz` files in `models`.
- After editing a `.blend`, run `export_models.py` in Blender. `build_models.py -- --replace` overwrites manual edits.

## Order of work

1. Choose the music and write down the beat times.
2. Code the main loop with empty parts, so the cuts can be felt before any effect exists.
3. Code the three key parts: **3, 9, 11**.
4. Code the opening and the ice: 1, 2, 10.
5. Code the rest: 5, 6, 8, 4, 7.
6. Join the parts, then polish.

Riskiest: 5, for speed on weak machines, and 9, because the names must be easy to read.

If time runs short, drop **7** first. Dropping **8** is harder, because part 9 needs the empty sand it leaves behind.

## Needed from you

1. The music.
2. The greetings list.
3. The secret message for the parachute.
4. The logo for the dot morph.
