pip freeze > requirements_linux.txt
pip freeze > requirements_windows.txt
pip install -r requirements_linux.txt
python -m pip install "qrcode[pil]"
