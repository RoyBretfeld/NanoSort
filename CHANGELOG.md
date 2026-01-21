# Changelog - NanoSort AI

## v1.0.1 (Current)
**Release Date: 2026-01-10**

### 🚀 New Features
- **Enhanced Schema R**: Added dedicated support for Audio, Video, and Images.
  - `07_Audio` (.mp3, .wav, etc.)
  - `08_Video` (.mp4, .mkv, etc.)
  - `09_Bilder` (.jpg, .png, etc.)
- **Intelligent Year Sorting**: Images in `09_Bilder` are now automatically sorted into subfolders by year (e.g., `09_Bilder/2024/`).
  - Uses EXIF Metadata (DateTimeOriginal) if available.
  - Fallback to File Modification Date if no EXIF found.
- **Dynamic Dashboard Grid**:
  - Tiles now resize dynamically to fill available width.
  - Improved visibility of large file counts with bigger icons.
- **Test Data Generator**: Added `generate_test_data.py` to create dummy files with specific years for testing.

### 🐛 Bug Fixes
- **Visual Dashboard**: Fixed an issue where connection lines pointed to "nowhere" by correcting target bucket Y-coordinates.
- **GUI Layout**: Fixed "Empty Footer Bar" issue in Organizer Mode by hiding unused frames.
- **Startup**: Fixed `IndentationError` in `app.py` that prevented startup.

### 💅 UI/UX Refinements
- **Branding**: Updated Footer Credits to "Developed by RH-IT".
- **Fonts**: Increased font sizes for Hardware Info and LLM Scanner for better readability.
- **Colors**: Assigned specific colors to new categories (Teal for Audio, Red for Video, Orange for Images).
