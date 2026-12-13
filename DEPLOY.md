# Deploying Smart QR Pro Live (Railway / Render / Hugging Face)

> **Why Railway or Render instead of Vercel?**  
> **Vercel** is a read-only *serverless* host (no persistent disk for SQLite `smart_qr.db` or saved QR PNGs, and OpenCV + Pillow exceeds Vercel's tight Lambda size/cold-start limits).  
> **Railway** and **Render** run a persistent Python/Docker server (`gunicorn` + SQLite + OpenCV + Pillow) with zero changes needed!

---

## Option 1: Railway.app (Fastest — 2 Minutes!)
This repository already includes `railway.json`, `Dockerfile`, and `Procfile` + Git initialized on `main`.

### Method A: Direct Upload via Railway CLI (No GitHub needed!)
Open PowerShell in `e:\Project\Team 18` and run:
```powershell
npx @railway/cli login
npx @railway/cli init
npx @railway/cli up
npx @railway/cli domain
```
Railway builds `Dockerfile`, runs healthcheck on `/health`, and prints your permanent `https://...up.railway.app` URL!

### Method B: Via GitHub + Railway Dashboard
1. Create a new repository on [GitHub](https://github.com/new) (e.g. `smart-qr-pro`).
2. Push this ready-to-deploy Git repo from PowerShell in `e:\Project\Team 18`:
   ```powershell
   git remote add origin https://github.com/<YOUR_USERNAME>/smart-qr-pro.git
   git push -u origin main
   ```
3. Go to [https://railway.com](https://railway.com) -> **New Project** -> **Deploy from GitHub repo** -> choose `smart-qr-pro`.
4. Under **Settings -> Networking**, click **Generate Domain** to get your permanent public link!

---

## Option 2: Render.com (Free Blueprint Deploy)
1. Push `e:\Project\Team 18` to GitHub (steps 1–2 above).
2. Go to [https://render.com](https://render.com) -> **New +** -> **Blueprint** (or **Web Service**).
3. Render reads `render.yaml` automatically (`gunicorn app:app`) and gives a permanent `https://smart-qr-pro.onrender.com` URL.

---

## Option 3: Hugging Face Spaces (Zero-Sleep Free Docker)
1. Go to [https://huggingface.co/new-space](https://huggingface.co/new-space) -> choose **Docker (Blank)**.
2. Upload the project files (excluding `cloudflared.exe`).
3. It runs `Dockerfile` automatically on port `7860`.
