SDXL Pro Studio is a professional web interface for AI image generation based on SDXL Turbo.
The project focuses on high-quality results, fast generation, and a clean, visually rich purple-themed UI.
Main features:
AI image generation using SDXL Turbo
Prompt enhancement based on sharpness and realism settings
Ready-to-use prompt presets
Random prompt generator
Voice input via browser speech recognition
Adjustable generation parameters: steps, scale, image size, sharpness, realism
Generation progress indicator
Ability to cancel generation
Image history gallery
Fullscreen image preview
Image download and deletion
Gallery cleanup
Technologies used:
Frontend:
HTML5
CSS3
Vanilla JavaScript
Web Speech API
Backend (expected):
Python
Flask
SDXL Turbo model or API
API endpoints expected:
POST /generate – generate an image
GET /history – load image history
POST /delete-image – delete a single image
POST /clear-history – clear all images
Default generation settings:
steps: 6
scale: 1.4
