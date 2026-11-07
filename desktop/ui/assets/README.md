# Dashboard icons

These SVGs are local exports of the exact icons in the approved Figma dashboard:
https://www.figma.com/design/18fEdEpQ1B6bpyOZCk8U9n/ig-download?node-id=6-594

| Asset | Figma layer | Origin |
| --- | --- | --- |
| play.svg | 12:326 | Material Design play_arrow_filled |
| pause.svg | 12:329 | Material Design pause |
| cancel.svg | 12:332 | Material Design close |
| retry.svg | 12:335 | Lucide rotate-ccw |
| folder.svg | 12:339 | Material Design folder |
| clear.svg | 12:342 | Lucide brush-cleaning |

The four full-slot SVGs have native 20 x 20 dimensions. The play/pause exports
contain the inner glyph (9.16667 x 11.6667 and 10 x 11.6667); render them centered
at their intrinsic dimensions inside a 20 x 20 slot. No source paths are rewritten.
Qt tints the rendered alpha mask for the current theme and disabled state.

Material Design icons: Apache-2.0, see LICENSE-material-icons.txt.
Lucide icons: ISC, see LICENSE-lucide.txt (including inherited Feather notices).
