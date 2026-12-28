# YouTube to MP3

A small web page that runs on your own computer. Paste a YouTube link, press
**Convert**, and download the audio as a 320 kbps MP3.

## What you need

- Windows
- [Python](https://www.python.org/downloads/) 3.10 or newer
- [Node.js](https://nodejs.org/) 22 or newer (used to read YouTube's pages)

## How to use it

1. On this page, press **Code**, then **Download ZIP**, and unzip it.
2. Double-click `start.bat`. The first run takes a minute to set things up.
3. Your browser opens the converter at `http://127.0.0.1:5005`.
4. Keep the black window open while you use it. Close it to stop.

## Good to know

- YouTube's audio is already compressed, so the MP3 can't sound better than the
  video does.
- Playlist links convert only the one video. Live streams aren't supported.
- Converted files are temporary, so download each one when it finishes.
- If conversions stop working, restart `start.bat`. It updates the downloader
  each time it starts.

## Please note

Only convert videos you own or have permission to download. YouTube's terms
generally don't allow downloading other people's videos without it.

## Built with

[yt-dlp](https://github.com/yt-dlp/yt-dlp), [FFmpeg](https://ffmpeg.org/) and
[Flask](https://flask.palletsprojects.com/).

## License

[MIT](LICENSE). The tools listed above have their own licenses.
