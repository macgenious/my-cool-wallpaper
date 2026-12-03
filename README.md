# Wallhaven Wallpaper Generator for KDE Plasma
An interactive terminal application that automatically downloads random wallpapers from [Wallhaven](https://wallhaven.cc) through its  API's /search endpoint with sorting=random to get a random wallpaper matching your filters into a local folder. It is designed to work seamlessly with KDE Plasma's built-in slideshow wallpaper feature, which will automatically pick up new images from the target directory. A background thread handles downloads so the UI remains responsive.

## Features
- **Interactive Setup Wizard**: On first run, a terminal UI guides you through configuring your preferences.
- **Automated Downloads**: Fetches a new random wallpaper at a configurable interval.
- **Real-time Status**: A live dashboard shows the current configuration, download status, and recent activity.
- **Filtering Options**: Choose categories (General, Anime, People), purity levels, and minimum resolution.
- **Keyword Search**: Use Wallhaven's query syntax (e.g., `+landscape +mountains -dark`) for precise wallpaper selection.
- **Responsive UI**: Downloads run in a background thread, keeping the terminal interface smooth and interactive.
- **Persistent Configuration**: Settings are saved to `~/.config/wallhaven-wallpaper/config.json` and loaded on subsequent runs.

## Prerequisites
- **Python 3.8+**
- **KDE Plasma** (for the slideshow feature)
- **`requests` library**: Install with `pip install requests`
- A **Wallhaven API key** (optional, but recommended for higher rate limits)

## Installation & Running Locally
1.  **Clone or download the script**:
    Save the provided `script.py` file to a directory of your choice.

2.  **Install the dependency**:
    Open a terminal and run:
    ```bash
    pip install requests

3.  **Make the script executable (optional)**:
    chmod +x script.py

4.  **Run the application**:
    python3 script.py

    Useful keys:
    - s: Trigger an immediate download 
    - c: Open the setup wizard to change settings
    - q: Quit the application


5.  **Select the parameters**:
    - Directory path
    - Wallpaper category and purity
    - Resolution
    - Download interval
    - Keyboard filter
    - Wallhaven API

6. **KDE Plasma wallpaper config**:
    1. Right-click your desktop and select "Configure Desktop and Wallpaper".
    2. Click "Add Folder..." and select the same folder you configured in the script.
    3. Configure the rest of parameter as pleased.

## Troubleshooting
    - "API error": Check your internet connection. If you have an API key, ensure it's correct. Wallhaven may rate-limit requests without a key.
    - No wallpapers matched: Try broadening your filters (e.g., set resolution to "any" or remove keywords).
    - Downloads not appearing in KDE: Verify the folder path in both the script and Plasma's slideshow settings. Ensure the folder contains image files.
    - Terminal display issues: The UI uses curses. Resize your terminal window if elements appear cut off.

## License
    This project is provided as-is for personal use. Wallhaven content is subject to their terms of service.