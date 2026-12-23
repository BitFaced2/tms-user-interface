# Total Media Sports branding

The logo in `web/tms-logo.png` is an unchanged copy of the existing TMS asset:

`C:\Users\bit_f\Projects\TMS_server\branding\TMS_logo.png`

Identical copies were found in the TMS Scoreboard and TMS AI Integration projects. The logo is used in the sidebar.

The original square icon in `web/tms-icon.png` remains preserved unchanged from:

`C:\Users\bit_f\Projects\TMS_server\landing\src\app\icon.png`

That 256×256 asset was used for application icons in versions 0.1.1–0.1.3. Both supplied PNGs remain unchanged.

The interface uses a charcoal navigation area, white reading surfaces, TMS red accents, and blue primary controls to complement the logo. Green remains reserved for healthy/running indicators; amber remains reserved for warnings and unsaved settings.

The sidebar logo is included as the user's existing organizational branding. It is not a newly generated or redrawn mark.

## Custom application icon in 0.1.4

[`web/tms-automation-icon.png`](../web/tms-automation-icon.png) is a new icon created at the user's request using the built-in image-generation tool. It depicts a broadcast monitor with a white play symbol, red upper frame, blue lower frame, and charcoal rounded tile. The generated PNG is copied unchanged into the project, with its transparent outer background preserved.

The Windows build tool encodes the PNG as a multi-size ICO. The packaged file is `tms-automation.ico`; desktop and Start menu shortcuts explicitly reference it. The same design is used in the executable, installer, and browser tab. The existing sidebar logo is retained.

Final generation prompt:

> Use case: logo-brand. Asset type: custom Windows desktop application icon for TMS broadcast ad automation. Create one polished square icon, straight-on, designed to remain recognizable at 32 pixels. A bold white play triangle sits inside a compact dark charcoal broadcast monitor emblem, with a clean red upper accent and vivid blue lower accent suggesting a broadcast handoff. Use strong simple geometry, thick shapes, excellent contrast and restrained depth. Rounded-square charcoal tile, generous main symbol occupying most of the tile, modest transparent margin outside the tile. Palette: charcoal #13171e, TMS red #d91522, blue #005daa, white. No words, no letters, no tiny details, no arrows circling around the icon, no photographic background, no mockup or multiple variants. Transparent background outside the rounded square. Square 1024 by 1024 composition.

## Themes

Light mode retains the white panels and gray page. Dark mode uses charcoal/navy surfaces with light text, brighter status indicators, and separate warning/error colors. The top-right control stores the preference in browser local storage; before a selection, it follows the system color scheme. Browser extensions remain outside the app's control.
