Kölner Dom   |   Film edit   ·   Blender 5.2 LTS

Select 01 History or 02 Assembly from the scene selector. A single-reel build
shows only the requested film. The edit scene numbers belong to this file.
Frames match the cameras in scenes 08 and 09 of the architecture projects.
Frame 1 is timecode 00:00:00. Both edits use 2560 × 1440 at 24 fps.

Keep the two Chinese-named final MP4 files and the 剪辑素材 folder beside
Koelner_Dom_Edit.blend. Keep file names and relative paths intact.

Channels
    1   Sound from the matching finished MP4. A missing film leaves this track silent.
    2   Clean picture. Each shot references a separate range of the same film.
    3   Original Chinese title artwork, split by shot.
    4   Editable Chinese text.
    5   Editable English text.
    6   Editable German text.
    7   Fades to and from black.

Use the switches beside the channel names. Leave only one channel from 3
through 6 visible. Hide all four for clean picture. Select a text strip and
press N to edit its contents and styling. When rearranging shots, move the
matching picture, artwork and text strips together. Check the score timing
and timeline markers after a change. For the original title layout, edit
the strings and regenerate the artwork with film/artwork/titles.py.

Render Animation writes the active timeline beside this project in Exports.
The source video is compressed. Re-encoding, fades and colour management
can cause small differences from the release master. Use the architectural
projects and film/render.py to change the camera, geometry or lighting.
