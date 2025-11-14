🔧 REQUISITOS
- Windows com Python 3.9+ e PowerShell.
- Webcam (ou uma câmera IP na rede).
- Cloudflared instalado (para gerar URL pública).

☁️ INSTALAÇÃO DO CLOUDFLARED (ESCOLHA UM)
- Via winget: `winget install Cloudflare.cloudflared`
- Via Chocolatey: `choco install cloudflared -y`

🐍📦 BIBLIOTECAS PYTHON
- Instalar as dependências:
   `python -m pip install --upgrade pip`
   `python -m pip install flask opencv-python`

▶️ COMO EXECUTAR
- Para usar a webcam local e expor a URL pública:
  `python script-read-qrcode.py --source 0 --token MEU_TOKEN_SEGURO --tunnel --port 5001`

⚙️ PARÂMETROS IMPORTANTES
- --source 0   -> usa a webcam local. (Se for câmera IP, passe o host/IP.)
- --token       -> protege o stream; a URL vai incluir ?token=MEU_TOKEN_SEGURO
- --tunnel      -> inicia o túnel público via Cloudflare (Quick Tunnel).

🖥️ O QUE DEVE APARECER NO CONSOLE
- Quando um QR Code for detectado:
  **[QR LIDO]** <conteúdo_do_qr>
- Assim que a URL pública estiver pronta:
  **[PUBLIC_VIDEO_URL]** https://xxxx.trycloudflare.com/video.mjpg?token=MEU_TOKEN_SEGURO

🌐 ONDE ACESSAR
- Local (sem túnel): http://localhost:5000/video.mjpg?token=MEU_TOKEN_SEGURO
- Público (com túnel): use a URL exibida em **[PUBLIC_VIDEO_URL]**.
- Path com a última leitura: /last_code

💡 DICAS RÁPIDAS
- Se der erro “cloudflared não encontrado”, instale e/ou garanta que está no PATH.
- Se a câmera não abrir, feche apps que já estejam usando a webcam (Meet/Zoom/OBS).
- Para melhorar leitura de QR: boa iluminação, foco e distância adequados.