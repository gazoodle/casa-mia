# Cameras

The house's cameras, chosen from Home Assistant: their names, streams and controls, for
the commanders and the camera dashboard.

> **Maturity: Alpha.** Does its job every day in the author's house, but hasn't been tried in many others. Expect rough edges and changes. ([The levels](../README.md#maturity))

## What it's for

Every camera feature in Casa Mia starts from one list of cameras. You add each camera once
here, give it the name it shows everywhere, and say which of its streams to use; Camera
Commander and Auto Dashboards read it from here. It draws nothing itself.

## Switching it on

It is on whenever **Camera Commander** or **Auto Dashboards** is on in the app's
Configuration tab (Settings → Apps → Casa Mia → Configuration). The thumbnails need
Camera Commander.

The first time it starts, it takes the cameras from the Camera Dashboard (now Auto Dashboards), where they were
kept before, and logs `cameras: moved N cameras`.

## On the page

Every change is saved at once: there is no Save button.

- **+ Add cameras:** pick from Home Assistant's cameras. A camera with low, medium and
  high resolution channels (UniFi Protect's, for example) is added as one camera, its
  channels filled in.
- **Each row:** the camera's thumbnail, title and entity; its channels; its motion
  sensor; and its extras (zoom, PTZ presets, page controls).
- **Edit:**
  - **Title:** its name on the commander's tile and its page.
  - **Medium channel:** for the wall tablets and phones. **High channel:** for everyone
    else. Blank: the camera itself.
  - **Zoom:** a number entity, shown on its page, and as a **Zoom** button with the
    camera's controls on a Camera Commander card.
  - **PTZ presets** and **page controls** (a gate, a light): shown on its page, and on a
    Camera Commander card with the camera's controls.
- **Remove:** it also leaves every commander that shows it.

### Page controls

A camera's page controls are entities from Home Assistant that belong with what the
camera sees: the gate it looks at, the lock on the door, a light. Each has its entity, an
optional name and an optional icon; left blank, the entity's own name and icon are used.
**+ Control** adds one.

Each control also has **Two taps**. With it ticked, the first tap on the control's button
on a Camera Commander card only gets it ready, and a second tap works it, so a finger
brushing the button doesn't open the gate. It is ticked at first for a lock, a valve, a
siren, and a cover that is a garage door, a gate or a door. Tick it for any other control
that needs the same care, such as a switch or a button that opens a gate, or untick it.

<img src="../screenshots/cameras-controls.webp" alt="Editing the Entrance camera on the Cameras page. Under Page controls are two rows, lock.front_door named Front door with Two taps on and light.hall_light named Hall light with it off, and a + Control button. Under Controls on a full screen are a choice of Top, Bottom, Left or Right for a wide screen and for a tall one, each set to Right and above a small preview of the camera on that screen with the two buttons at the top of its right edge, then Along the edge (Left or top, Centre, Right or bottom) and a Background slider at 45%" width="480">

They are shown in three places, and a tap on one is Home Assistant's toggle in each:

- on the camera's page on the camera dashboard (see [Auto Dashboards](auto-dashboards.md));
- as buttons on a Camera Commander card's full screen for that camera;
- as buttons over the main camera on a Camera Commander card, when the card's **Its
  controls over the main camera** is on.

A camera's **PTZ presets** are shown on the card in the same two places, in the same bar
as its controls. A camera with up to three presets has a button for each. A camera with
more has one **PTZ** button, which opens the presets out as a second line beside the bar,
on the picture's side of it. A tap on a preset moves the camera.

**Controls on a full screen** sets how the buttons look on the card, in both of its
places. It is there for a camera that has controls or presets:

- **The edge** they go along: one choice for a wide screen and one for a tall one, so a
  tablet turned upright can have them somewhere else.
- **Along the edge:** at its start, its middle or its end.
- **Their size** is not set here. The buttons have Casa Mia's chip size, font and shape,
  the same on every device, in capitals. They start down the right edge from the top,
  wide or tall, a button's height in from each end of the edge, so the first one isn't
  hard against the frame.
- **When they don't fit:** the PTZ presets go behind the PTZ button. The buttons always
  keep their names, on a phone too.
- **A missed tap:** the area the buttons stand in takes a tap that lands between them or
  just beside one, so it doesn't open the camera full screen. While the PTZ presets are
  opened out, a tap anywhere else on the camera puts them away.
- **Background:** how solid the black behind the buttons is, from clear to solid (45%
  unless you change it). A button is coloured while its entity is on. The Camera
  Commander's pills and chips beside the camera's name (LIVE, the channel's bars and
  the detections) use the same setting when the camera is the main one.

The two previews show the camera on a 1280 × 800 tablet, wide and upright, drawn to
scale. The buttons themselves are described under
[Controls and buttons over the main camera](camera-commander.md#controls-and-buttons-over-the-main-camera).

### Motion

The **Motion** column shows the camera's motion sensor: a motion binary sensor on the
camera's own device, else one named after the camera. Track motion and the Camera
Commander card's motion dot use the same one.

Many cameras can switch their own motion detection off (UniFi Protect's **Motion**
switch, a Kiosk Satellite tablet's **Screensaver motion detection**). While it is off the
camera's motion sensor never turns on, so the camera takes no part in Track motion or the
motion dot. The page warns above the list, naming those cameras, and each one's Motion
column has the switch, to turn it back on from here.

### The live view

Tap a camera's thumbnail to watch it live:

- a button for each of its channels (camera, low, medium, high), through Home
  Assistant's WebRTC where it offers it, else its MJPEG stream; the size it arrives at is
  shown under the picture;
- its **motion sensor**, followed live: a dot that pulses red while it sees motion, and
  since when;
- its **motion detection switch**, to flip while you watch.

## Troubleshooting

- **No thumbnails:** they come from the compositor; switch on **Camera Commander**.
- **A camera never sees motion:** check the warning above the list; its motion detection
  may be off. Otherwise the camera may have no motion sensor Casa Mia can find (the
  Motion column says none).
- **The log** has a line for every save (`cameras: saved N (added …; removed …;
  changed …)`) and every live view (`cameras: live view of …`).
