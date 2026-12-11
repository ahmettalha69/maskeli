@echo off
chcp 65001 >nul
cd /d "%~dp0\.."
title Maskeli.exe hazirlaniyor

where py >nul 2>nul && (set PY=py) || (set PY=python)

echo [1/3] Gerekli paketler kuruluyor...
%PY% -m pip install --quiet --upgrade pip
%PY% -m pip install --quiet -e ".[panel,dev]" pyinstaller || goto hata

echo [2/3] Testler Windows uzerinde calistiriliyor...
%PY% -m pytest -q || goto hata

echo [3/3] Maskeli.exe olusturuluyor (1-3 dakika surebilir)...
%PY% -m PyInstaller --noconfirm --clean --onefile --windowed --name Maskeli --icon paketleme\maskeli.ico --paths src --collect-submodules maskeli --collect-data maskeli --collect-data docx --collect-data pptx --collect-all tkinterdnd2 --collect-all pypdfium2 --collect-all pypdfium2_raw --distpath dist --workpath build paketleme\panel_giris.py || goto hata

echo.
echo Hazir: dist\Maskeli.exe
echo Bu dosyayi Python kurulu olmayan bilgisayarlara da kopyalayabilirsiniz.
echo Dosyalari Maskeli.exe simgesinin uzerine surukleyip birakmak da calisir.
explorer dist
pause
exit /b 0

:hata
echo.
echo Bir hata olustu. Yukaridaki mesaji kopyalayip Claude a gonderin.
pause
exit /b 1
