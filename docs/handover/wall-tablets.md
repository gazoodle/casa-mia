# The wall tablets: notes for agents

Moved out of `HANDOVER.md` word for word on 2026-11-30, so that it is read only when working on this part; HANDOVER keeps a short entry pointing here. Keep it current as the work changes, and compress old history as HANDOVER's own rule says.


## Where things stood on 2026-11-30 (from HANDOVER)

- **The wall tablets' live video** (investigated 2026-10-19 and 2026-11-10):
  - **Causes:** the old card gave up after two failed starts until the page reloaded
    (fixed in step 3). And the cameras' streams are H.265 (seen in go2rtc's stream list),
    which go2rtc answers with no video at all for a browser that didn't offer H.265 (seen
    with headless Chromium). On 2026-11-10 b22's card said exactly that on every wall
    tablet but the test one, all the same model (Tab M9, Android 15). The one difference:
    the test tablet's Android System WebView had been updated by hand over adb to 157 on
    2026-10-28; the others were on the factory 131. 157 was installed on the other three
    the same way (`adb install -r` of the APK pulled from the test tablet), and the main
    camera came up "(live)". The same APK then worked on the three Tab M10 3rd gen
    (TB310FU, Android 13, factory WebView 126), so all seven wall tablets run 157 and show
    "(live)" (2026-11-10). After an install, check Kiosk Satellite is running: on one
    tablet it stopped and stayed stopped because Settings was in front.
  - **The tablets have no Play Store**, so WebView never updates by itself (BACKLOG).
    Rollback for one tablet: `adb uninstall com.google.android.webview` (back to 131).
  - **The model names above are doubtful** (checked 2026-11-27): the Android 15 tablets
    report `TB305FU`, "Lenovo Tab One", MediaTek MT8786 (`mt6768`); `TB310FU` is the Tab
    M9's number, so the Android 13 three are probably Tab M9s. Read `getprop
    ro.product.model` and `ro.soc.model` before relying on either.
  - **Their size limit** (2026-11-27, b36): the MT8786's H.265 decoder
    (`c2.mtk.hevc.decoder`, `/vendor/etc/media_codecs_c2.xml`) takes at most 2560 x 1440
    (performance point 1080p30), and WebView has no software H.265, so every 4K and
    2688 x 1512 high channel ends "no video arrived"; only the doorbells' 1600 x 1200
    plays. Trying one also stalled the channel already on screen (the box's log, three
    times in the same second), which is why b31's full screen fell from M to L; a
    1600 x 1200 high beside its medium did not. WebView knows its limit:
    `navigator.mediaCapabilities.decodingInfo({type: "webrtc"})` says "not supported"
    for exactly those sizes, so the card asks it (`common.ts: playable`), with each
    channel's codec read by the app's survey (`streams.first_frame`, kept with the
    sizes; a size or codec newly read is pushed, `commander/live.py: check_channels`;
    before it, sizes waited for the 30 s health poll). The stall itself was not seen in logcat: the video driver logs every frame,
    so a tablet's log buffer holds about 20 s. Kiosk Satellite's Remote API: `POST
    /api/login {password}` gives a bearer token, then `POST /api/commands/evalJs
    {code}` (port 2324 over `adb forward`).
  - **The large wall tablet is another model** (2026-11-27, b37): a Lenovo Idea Tab Plus
    (`TB361FU`, Android 16, MediaTek MT8755) with the same 2560 x 1440 H.265 limit. It
    came with WebView 140, whose `decodingInfo({type: "webrtc"})` says yes at any size
    (even 7680 x 4320), so b36's card tried its 4K high channels there. Asked with
    `type: "file"`, 140 answers right, so the card now asks both ways and a no from
    either leaves the channel out. 157 was then installed there the same way as on the
    others. For H.264 both questions say yes at every size on 157 (a software decoder,
    not seen playing at 4K). Android 15 and later blank Developer options in the VNC
    view until `disable_screen_share_protections_for_apps_and_notifications` is 1 and
    droidVNC-NG is restarted (`docs/run-the-house-from-your-desk.md`);
    `provision-tablet.sh` sets it since 2026-11-27.
  - **Not fixed:** the Cameras live view (`LiveView.tsx`) now names an unplayable format,
    but has no timeout and no MJPEG fallback.
  - **Open:** whether a stalled WebRTC stream can fool the lease (`requestVideoFrameCallback`
    on a repeated frame); if seen again, compare screencaps and renew only when
    `rtpTimestamp` moves. go2rtc's API is on the box's port 1984, RTSP on 8554; a UDP STUN
    probe from the Mac proves nothing, so don't repeat it. Headless Chromium connects only
    the first pair of WebRTC peers made in one page, so a second session can't be tested
    with same-page peers: use a real go2rtc.
- **Remote control** (2026.10.12-b2 to b5): working on every wall tablet, Android Settings
  included. DuraSpeed is off on every Tab M9 (2026-10-31), but the last two haven't been
  rebooted since, which clears Android's mark against KS. Kiosk Mode was switched off on the fleet leader for the setup walk: check it is back on.
  What's left, the after-reboot routine and the helper app idea are in BACKLOG.
- **Setting a tablet up:** the scratch scripts of 2026-10-30 (VNC probe, port scan, setup,
  tidy) were throw-away; the steps are in BACKLOG's "Run the whole house from your desk",
  and `provision-tablet.sh` in `../tablet-provision`.
- **Measuring junk on a tablet:** Kiosk Satellite's Remote API (port 2324, over `adb
  forward`) has `evalJs` and `loadUrl`, so a change can be tried on the page in place, or a
  built bundle shown from the Mac over `adb reverse`; junk is the count of pure black
  pixels in `adb exec-out screencap`.
