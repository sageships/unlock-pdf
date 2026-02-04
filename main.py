from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import StreamingResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import pikepdf
import io
import os

app = FastAPI(title="PDF Unlocker API")

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/", response_class=HTMLResponse)
async def home():
    return """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>🔓 PDF Unlocker</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <style>
        body { 
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
            min-height: 100vh;
        }
        .drop-zone {
            transition: all 0.3s ease;
        }
        .drop-zone.dragover {
            border-color: #a855f7;
            background: rgba(168, 85, 247, 0.1);
        }
        .spinner {
            border: 4px solid rgba(255,255,255,0.1);
            border-left-color: #a855f7;
            border-radius: 50%;
            width: 48px;
            height: 48px;
            animation: spin 1s linear infinite;
        }
        @keyframes spin {
            to { transform: rotate(360deg); }
        }
    </style>
</head>
<body class="text-white">
    <div class="container mx-auto px-4 py-12 max-w-xl">
        <div class="text-center mb-8">
            <h1 class="text-4xl font-bold mb-2">🔓 PDF Unlocker</h1>
            <p class="text-gray-400">Remove passwords & restrictions from any PDF</p>
            <p class="text-green-400 text-sm mt-2">✓ Works with password-protected PDFs!</p>
        </div>

        <form id="uploadForm" class="space-y-4">
            <div id="dropZone" class="drop-zone border-2 border-dashed border-gray-600 rounded-2xl p-12 text-center cursor-pointer hover:border-gray-500 hover:bg-white/5">
                <input type="file" id="fileInput" name="file" accept=".pdf" class="hidden" required>
                <div id="dropContent">
                    <div class="text-6xl mb-4">📄</div>
                    <p class="text-xl font-medium">Drop your PDF here</p>
                    <p class="text-gray-400 mt-2">or click to browse</p>
                </div>
                <div id="fileInfo" class="hidden">
                    <div class="text-4xl mb-2">📑</div>
                    <p id="fileName" class="text-lg font-medium text-purple-400"></p>
                </div>
            </div>

            <div id="passwordSection" class="hidden">
                <label class="block text-gray-300 mb-2">🔑 PDF Password (if required):</label>
                <input type="password" id="password" name="password" placeholder="Leave empty if no password" 
                    class="w-full px-4 py-3 bg-white/10 border border-gray-600 rounded-lg text-white placeholder-gray-500 focus:outline-none focus:border-purple-500">
            </div>

            <button type="submit" id="unlockBtn" disabled
                class="w-full py-4 bg-purple-600 hover:bg-purple-700 disabled:bg-gray-600 disabled:cursor-not-allowed rounded-xl text-white font-semibold text-lg transition-colors">
                🔓 Unlock PDF
            </button>
        </form>

        <div id="loading" class="hidden text-center py-8">
            <div class="spinner mx-auto mb-4"></div>
            <p class="text-gray-300">Processing your PDF...</p>
            <p class="text-gray-500 text-sm">This may take a moment for large files</p>
        </div>

        <div id="error" class="hidden mt-4 p-4 bg-red-500/20 border border-red-500/50 rounded-xl text-red-300"></div>
        
        <div id="success" class="hidden mt-4 p-4 bg-green-500/20 border border-green-500/50 rounded-xl text-green-300">
            ✅ PDF unlocked successfully! Download starting...
        </div>

        <div class="mt-8 text-center text-gray-500 text-sm space-y-1">
            <p>🔒 Files are processed securely and deleted immediately after</p>
            <p>📁 Supports all types of PDF encryption</p>
        </div>

        <footer class="mt-12 text-center text-gray-600 text-sm">
            Built with 🦞 by <a href="https://github.com/sageships" class="text-purple-400 hover:underline">Sage</a>
        </footer>
    </div>

    <script>
        const dropZone = document.getElementById('dropZone');
        const fileInput = document.getElementById('fileInput');
        const dropContent = document.getElementById('dropContent');
        const fileInfo = document.getElementById('fileInfo');
        const fileName = document.getElementById('fileName');
        const passwordSection = document.getElementById('passwordSection');
        const unlockBtn = document.getElementById('unlockBtn');
        const uploadForm = document.getElementById('uploadForm');
        const loading = document.getElementById('loading');
        const errorDiv = document.getElementById('error');
        const successDiv = document.getElementById('success');

        // Click to browse
        dropZone.addEventListener('click', () => fileInput.click());

        // Drag and drop
        dropZone.addEventListener('dragover', (e) => {
            e.preventDefault();
            dropZone.classList.add('dragover');
        });
        dropZone.addEventListener('dragleave', () => {
            dropZone.classList.remove('dragover');
        });
        dropZone.addEventListener('drop', (e) => {
            e.preventDefault();
            dropZone.classList.remove('dragover');
            if (e.dataTransfer.files[0]) {
                fileInput.files = e.dataTransfer.files;
                handleFileSelect(e.dataTransfer.files[0]);
            }
        });

        // File selection
        fileInput.addEventListener('change', (e) => {
            if (e.target.files[0]) {
                handleFileSelect(e.target.files[0]);
            }
        });

        function handleFileSelect(file) {
            if (file.type !== 'application/pdf') {
                showError('Please select a PDF file');
                return;
            }
            fileName.textContent = file.name;
            dropContent.classList.add('hidden');
            fileInfo.classList.remove('hidden');
            passwordSection.classList.remove('hidden');
            unlockBtn.disabled = false;
            hideMessages();
        }

        function showError(msg) {
            errorDiv.textContent = '⚠️ ' + msg;
            errorDiv.classList.remove('hidden');
            successDiv.classList.add('hidden');
        }

        function hideMessages() {
            errorDiv.classList.add('hidden');
            successDiv.classList.add('hidden');
        }

        // Form submit
        uploadForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            hideMessages();
            
            const formData = new FormData();
            formData.append('file', fileInput.files[0]);
            formData.append('password', document.getElementById('password').value);

            // Show loading
            uploadForm.classList.add('hidden');
            loading.classList.remove('hidden');

            try {
                const response = await fetch('/unlock', {
                    method: 'POST',
                    body: formData
                });

                if (!response.ok) {
                    const error = await response.json();
                    throw new Error(error.detail || 'Failed to unlock PDF');
                }

                // Download the file
                const blob = await response.blob();
                const url = URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = fileInput.files[0].name.replace('.pdf', '_unlocked.pdf');
                document.body.appendChild(a);
                a.click();
                document.body.removeChild(a);
                URL.revokeObjectURL(url);

                successDiv.classList.remove('hidden');
            } catch (err) {
                showError(err.message);
            } finally {
                loading.classList.add('hidden');
                uploadForm.classList.remove('hidden');
            }
        });
    </script>
</body>
</html>
    """

@app.post("/unlock")
async def unlock_pdf(file: UploadFile = File(...), password: str = Form("")):
    if not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Please upload a PDF file")
    
    try:
        # Read the uploaded file
        contents = await file.read()
        input_pdf = io.BytesIO(contents)
        
        # Try to open and decrypt the PDF
        try:
            if password:
                pdf = pikepdf.open(input_pdf, password=password)
            else:
                # Try without password first
                try:
                    pdf = pikepdf.open(input_pdf)
                except pikepdf.PasswordError:
                    # Try with empty password
                    try:
                        pdf = pikepdf.open(input_pdf, password="")
                    except:
                        raise HTTPException(
                            status_code=400, 
                            detail="This PDF requires a password. Please enter the password and try again."
                        )
        except pikepdf.PasswordError:
            raise HTTPException(
                status_code=400, 
                detail="Incorrect password. Please check and try again."
            )
        
        # Save without encryption
        output_pdf = io.BytesIO()
        pdf.save(output_pdf)
        pdf.close()
        output_pdf.seek(0)
        
        # Return the unlocked PDF
        return StreamingResponse(
            output_pdf,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename={file.filename.replace('.pdf', '_unlocked.pdf')}"
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process PDF: {str(e)}")

@app.get("/health")
async def health():
    return {"status": "ok"}
