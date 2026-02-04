# 🔓 PDF Unlocker

A free, open-source clone of ilovepdf's unlock PDF feature.

## Features

- ✅ Unlock password-protected PDFs
- ✅ Remove editing/printing restrictions
- ✅ Works with all encryption types
- ✅ Files processed securely and deleted immediately
- ✅ Beautiful, responsive UI

## How It Works

Uses **pikepdf** (which wraps qpdf) to properly decrypt PDFs on the server-side.

## Deploy

### Railway (Recommended)
[![Deploy on Railway](https://railway.app/button.svg)](https://railway.app/template)

### Render
Connect this repo to [Render](https://render.com) and it will auto-deploy.

### Local Development

```bash
# Install dependencies
pip install -r requirements.txt

# Run
uvicorn main:app --reload
```

Visit http://localhost:8000

## Tech Stack

- **Backend**: FastAPI + pikepdf
- **Frontend**: Vanilla HTML/JS + Tailwind CSS
- **Deployment**: Docker

## License

MIT

---

Built with 🦞 by [Sage](https://github.com/sageships)
