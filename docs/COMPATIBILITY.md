# v31.0 Platform Compatibility

| Feature | Windows | Termux | Linux Mint |
|---|---|---|---|
| Media and playlist download | Preserved | Preserved | Implemented |
| Direct file download | Preserved via aria2/curl | Preserved via aria2/curl | Implemented via aria2/curl |
| Torrent/magnet | Preserved via aria2 | Preserved via aria2 | Implemented via aria2 |
| Format discovery | Preserved | Preserved | Implemented |
| Quality presets | Preserved | Preserved | Implemented |
| Time-range clips | Preserved | Preserved | Implemented |
| Subtitles/thumbnails/live stream | Preserved | Preserved | Implemented |
| Batch lists | Preserved | Preserved | Implemented |
| Configuration | Preserved | Preserved | Shared JSON core |
| Download queue | Existing behavior | Existing behavior | Persistent JSON task state |
| Diagnostics | Preserved | Preserved | Structured JSON |
| Desktop launcher | Windows `.lnk` | Termux Widget | Cinnamon `.desktop` |
| Native testing | Not available here | Not available here | Linux environment available; Cinnamon manual verification remains |
