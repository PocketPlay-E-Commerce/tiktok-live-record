@echo off
cd /d "%~dp0"
python -c "import yt_dlp, curl_cffi" 2>nul || python -m pip install -U "yt-dlp[default,curl-cffi]" || (echo Loi cai dat. Kiem tra Python da co trong PATH chua. & pause & exit /b 1)
where ffmpeg >nul 2>nul || (winget install -e --id Gyan.FFmpeg & echo Dong cua so nay roi mo lai record.bat. & pause & exit /b)
python record.py || pause
