// -- shared helpers --------------------------------------------------------

function getScrollProgress() {
    const scrollY = window.scrollY;
    const pageHeight = document.documentElement.scrollHeight - window.innerHeight;
    return { scrollY, scrollProgress: scrollY / pageHeight };
}

function getUploadArea(type) {
    return type === 'subject'
        ? document.getElementById('fileUploadArea')
        : document.getElementById('fileUploadAreaClothing');
}

function downloadBlob(imageUrl, filename) {
    fetch(imageUrl)
        .then(response => response.blob())
        .then(blob => {
            const link = document.createElement('a');
            link.href = URL.createObjectURL(blob);
            link.download = filename;
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);
        })
        .catch(() => alert('Could not download the image.'));
}

// -- scroll animations -----------------------------------------------------

function updateScrollAnimations() {
    const shape = document.getElementById('floatingShape');
    const curtainLeft = document.querySelector('.curtain-left');
    const curtainRight = document.querySelector('.curtain-right');
    const backgroundLayer = document.getElementById('backgroundLayer');
    const scrollIndicator = document.querySelector('.scroll-indicator');

    if (!shape || !curtainLeft || !curtainRight || !backgroundLayer || !heroContent || !scrollIndicator) return;

    const { scrollY, scrollProgress } = getScrollProgress();

    if (scrollY > 0) {
        shape.style.animation = 'none';
    } else {
        shape.style.animation = 'float 6s ease-in-out infinite';
    }

    // Animate floating shape - make it wider as we scroll
    const rotationX = scrollProgress * 360;
    const rotationY = scrollProgress * 180;
    const scale = 1 + (scrollProgress * 0.5);
    const scaleX = 1 + (scrollProgress * 2);
    const scaleY = 1 + (scrollProgress * 0.3);
    
    const opacity = Math.max(0, 1 - scrollProgress);
    
    shape.style.transform = `
        translate(-50%, -50%)
        rotateX(${rotationX}deg)
        rotateY(${rotationY}deg)
        scale3d(${Math.min(scaleX, 3)}, ${Math.min(scaleY, 1.8)}, ${Math.min(scale, 1.5)})
    `;
    
    const faces = shape.querySelectorAll('.shape-face');
    faces.forEach(face => {
        face.style.opacity = opacity;
    });

    // Animate curtains
    const animationEndScroll = 500;
    let curtainScale = 1 - (scrollY / animationEndScroll);
    curtainScale = Math.max(0, Math.min(1, curtainScale));

    curtainLeft.style.transform = `scaleX(${curtainScale})`;
    curtainRight.style.transform = `scaleX(${curtainScale})`;

    if (curtainScale === 0) {
        backgroundLayer.classList.add('visible');
    } else {
        backgroundLayer.classList.remove('visible');
    }

    // Animate hero content fade out
    const heroFadeStart = 100;
    const heroFadeEnd = 300;

    if (scrollY > heroFadeStart) {
        const fadeProgress = Math.min(1, (scrollY - heroFadeStart) / (heroFadeEnd - heroFadeStart));
        heroContent.style.opacity = 1 - fadeProgress;
        heroContent.style.transform = `translateY(${-50 * fadeProgress}px)`;
        scrollIndicator.style.opacity = 1 - fadeProgress;
        scrollIndicator.style.transform = `translateX(-50%) translateY(${-20 * fadeProgress}px)`;
    } else {
        heroContent.style.opacity = 1;
        heroContent.style.transform = 'translateY(0px)';
        scrollIndicator.style.opacity = 1;
        scrollIndicator.style.transform = 'translateX(-50%) translateY(0px)';
    }
}

// Scroll-based fade-in animations for fixed sections
function setupScrollAnimations() {
    const inputSection = document.getElementById('inputSection');
    const outputSection = document.getElementById('outputSection');
    
    if (inputSection && outputSection) {
        inputSection.style.opacity = '0';
        outputSection.style.opacity = '0';
        inputSection.style.transition = 'opacity 1.5s ease-out';
        outputSection.style.transition = 'opacity 1.5s ease-out';
    }
}

// Function to handle scroll-based fade-in based on cube opacity
function handleScrollFadeIn() {
    const inputSection = document.getElementById('inputSection');
    const outputSection = document.getElementById('outputSection');
    const generateBtn = document.getElementById('generateBtn');
    const shape = document.getElementById('floatingShape');
    
    if (!inputSection || !outputSection || !generateBtn || !shape) return;
    
    const { scrollProgress } = getScrollProgress();
    const cubeOpacity = Math.max(0, 1 - scrollProgress);
    
    const cubeOpacityThreshold = 0.1;
    
    if (cubeOpacity <= cubeOpacityThreshold) {
        const fadeProgress = (cubeOpacityThreshold - cubeOpacity) / cubeOpacityThreshold;
        
        const inputOpacity = Math.min(1, fadeProgress * 1.5);
        inputSection.style.opacity = inputOpacity;
        const inputX = window.innerWidth * -0.06;
        const inputY = window.innerHeight * 0.25;
        inputSection.style.transform = `translateX(${inputX}px) translateY(${inputY}px)`;
        
        const outputFadeProgress = Math.max(0, fadeProgress - 0.3);
        const outputOpacity = Math.min(1, outputFadeProgress * 1.5);
        outputSection.style.opacity = outputOpacity;
        const outputX = window.innerWidth * 0.057;
        const outputY = window.innerHeight * 0.25;
        outputSection.style.transform = `translateX(${outputX}px) translateY(${outputY}px)`;
        
        const buttonOpacity = Math.min(1, fadeProgress * 1.2);
        generateBtn.style.opacity = buttonOpacity;
        const buttonX = window.innerWidth * 0;
        const buttonY = window.innerHeight * 0.06;
        generateBtn.style.transform = `translateX(${buttonX}px) translateY(${buttonY}px)`;
    } else {
        inputSection.style.opacity = '0';
        const inputX = window.innerWidth * -0.1;
        inputSection.style.transform = `translateX(${inputX}px) translateY(0px)`;
        
        outputSection.style.opacity = '0';
        const outputX = window.innerWidth * 0.1;
        outputSection.style.transform = `translateX(${outputX}px) translateY(0px)`;
        
        generateBtn.style.opacity = '0';
        const buttonX = window.innerWidth * 0;
        const buttonY = window.innerHeight * 0.2;
        generateBtn.style.transform = `translateX(${buttonX}px) translateY(${buttonY}px)`;
    }
}

// -- image generation -------------------------------------------------------

async function generateImage() {
    const fileInput = document.getElementById('file-input');
    const fileInputClothing = document.getElementById('file-input-clothing');
    const generateBtn = document.getElementById('generateBtn');
    const placeholder = document.getElementById('placeholder');
    const loadingAnimation = document.getElementById('loadingAnimation');
    const imageContainer = document.getElementById('imageContainer');
    const downloadBtn = document.getElementById('downloadBtn');
    const stylistNotes = document.getElementById('stylistNotes');

    if (!fileInput.files || fileInput.files.length === 0) {
        alert('Please upload your photo first.');
        return;
    }

    if (!fileInputClothing.files || fileInputClothing.files.length === 0) {
        alert('Please upload a clothing item first.');
        return;
    }

    // Start loading state
    generateBtn.textContent = 'Uploading...';
    generateBtn.classList.add('loading');
    generateBtn.disabled = true;
    placeholder.style.display = 'none';
    loadingAnimation.classList.add('active');
    downloadBtn.classList.remove('visible');
    stylistNotes.classList.remove('visible');

    const existingImg = imageContainer.querySelector('.generated-image');
    if (existingImg) {
        existingImg.remove();
    }

    try {
        const imageUploadService = new ImageUploadService();
        window.imageUploadService = imageUploadService;
        
        const userImageFile = fileInput.files[0];
        const clothingImageFile = fileInputClothing.files[0];

        generateBtn.textContent = 'Uploading your photo to Cloudinary...';
        const userImageResult = await imageUploadService.uploadImageWithProgress(
            userImageFile, 
            'subject',
            (progress) => {
                generateBtn.textContent = `Uploading photo... ${Math.round(progress)}%`;
            }
        );
        
        generateBtn.textContent = 'Uploading clothing item to Cloudinary...';
        const clothingImageResult = await imageUploadService.uploadImageWithProgress(
            clothingImageFile, 
            'clothing',
            (progress) => {
                generateBtn.textContent = `Uploading clothing... ${Math.round(progress)}%`;
            }
        );

        console.log('User image Cloudinary URL:', userImageResult.url);
        console.log('Clothing image Cloudinary URL:', clothingImageResult.url);
        
        window.uploadedImages = {
            subjectImageUrl: userImageResult.url,
            clothingImageUrl: clothingImageResult.url
        };

        showUploadedUrl(userImageResult.url, 'subject');
        showUploadedUrl(clothingImageResult.url, 'clothing');

        generateBtn.textContent = 'Sending to try-on service...';
        
        const encodedSubjectUrl = encodeURIComponent(userImageResult.url);
        const encodedClothesUrl = encodeURIComponent(clothingImageResult.url);
        
        const backendUrl = `http://127.0.0.1:8100/output?subject_url=${encodedSubjectUrl}&clothes_url=${encodedClothesUrl}`;
        
        console.log('Sending request to backend:', backendUrl);
        
        const response = await fetch(backendUrl, {
            method: 'GET',
            headers: {
                'Accept': 'application/json',
            }
        });

        if (!response.ok) {
            throw new Error(`Backend request failed: ${response.status} ${response.statusText}`);
        }

        const result = await response.json();
        const resultImageUrls = result.imageUrl;

        console.log('Received image URLs from backend:', resultImageUrls);
        
        const imageUrls = Array.isArray(resultImageUrls) ? resultImageUrls : [resultImageUrls];
        
        if (!imageUrls.length || !imageUrls.every(url => {
            const cleanUrl = url.replace(/^"|"$/g, '');
            return cleanUrl && cleanUrl.startsWith('http');
        })) {
            throw new Error('Invalid image URLs received from backend');
        }

        window.generatedImageUrls = imageUrls.map(url => url.replace(/^"|"$/g, ''));
        
        loadingAnimation.classList.remove('active');
        
        const imgContainer = document.getElementById('imageContainer');
        imgContainer.innerHTML = ''; 
        
        const gridContainer = document.createElement('div');
        gridContainer.className = 'image-grid';
        
        let loadedImages = 0;
        const totalImages = imageUrls.length;
        
        imageUrls.forEach((imageUrl, index) => {
            const cleanImageUrl = imageUrl.replace(/^"|"$/g, '');
            
            const imageItem = document.createElement('div');
            imageItem.className = 'image-item';
            
            const img = document.createElement('img');
            img.src = cleanImageUrl;
            img.className = 'generated-image';
            img.alt = `Virtually styled look ${index + 1}`;
            
            const downloadButton = document.createElement('button');
            downloadButton.className = 'image-download-btn';
            downloadButton.innerHTML = '&darr;';
            downloadButton.title = `Download image ${index + 1}`;
            downloadButton.onclick = () => downloadSingleImage(cleanImageUrl, index + 1);
            
            imageItem.appendChild(img);
            imageItem.appendChild(downloadButton);
            gridContainer.appendChild(imageItem);
            
            img.onload = () => {
                loadedImages++;
                if (loadedImages === totalImages) {
                    const note = `${totalImages} custom look${totalImages > 1 ? 's have' : ' has'} been generated using AI try-on technology!`;
                    stylistNotes.textContent = note;
                    stylistNotes.classList.add('visible');

                    const downloadBtnElement = document.getElementById('downloadBtn');
                    if (totalImages > 1) {
                        downloadBtnElement.textContent = `Save All ${totalImages} Looks`;
                    } else {
                        downloadBtnElement.textContent = 'Save Look';
                    }
                    
                    downloadBtn.classList.add('visible');

                    generateBtn.textContent = 'Try It On';
                    generateBtn.classList.remove('loading');
                    generateBtn.disabled = false;
                    
                    console.log('All images successfully uploaded to Cloudinary and processed');
                }
            };
            
            img.onerror = () => {
                console.error(`Failed to load image ${index + 1}:`, cleanImageUrl);
            };
        });
        
        imgContainer.appendChild(gridContainer);
    } catch (error) {
        console.error('Try-on processing failed:', error);
        alert(`Try-on processing failed: ${error.message}. Please try again.`);
        
        console.error('Cloudinary upload or processing error:', error);
        
        generateBtn.textContent = 'Try It On';
        generateBtn.classList.remove('loading');
        generateBtn.disabled = false;
        loadingAnimation.classList.remove('active');
        placeholder.style.display = 'block';
    }
}

// -- download helpers -------------------------------------------------------

function downloadSingleImage(imageUrl, index) {
    downloadBlob(imageUrl, `my-new-look-${index}.jpg`);
}

function downloadImage() {
    if (window.generatedImageUrls && window.generatedImageUrls.length > 0) {
        if (window.generatedImageUrls.length === 1) {
            downloadSingleImage(window.generatedImageUrls[0], 1);
        } else {
            window.generatedImageUrls.forEach((imageUrl, index) => {
                setTimeout(() => {
                    downloadSingleImage(imageUrl, index + 1);
                }, index * 500);
            });
        }
    } else if (window.generatedImageData) {
        downloadBlob(window.generatedImageData, 'my-new-look.jpg');
    }
}

// -- file input handling ----------------------------------------------------

function handleFileInputChange(fileInput, uploadText, uploadArea, type) {
    if (fileInput.files.length > 0) {
        const file = fileInput.files[0];
        const imageUploadService = new ImageUploadService();

        try {
            imageUploadService.validateImageFile(file);

            uploadText.textContent = `File selected: ${file.name} (${imageUploadService.formatFileSize(file.size)})`;
            uploadArea.classList.add('has-file');

            showImagePreview(file, type);
        } catch (error) {
            uploadText.textContent = `Error: ${error.message}`;
            uploadArea.classList.remove('has-file');
            hideImagePreview(type);
        }
    } else {
        uploadText.textContent = 'Click or drag to upload';
        uploadArea.classList.remove('has-file');
        hideImagePreview(type);
    }
}

function setupFileInput() {
    const fileInput = document.getElementById('file-input');
    const fileUploadArea = document.getElementById('fileUploadArea');
    const fileUploadText = document.getElementById('fileUploadText');

    const fileInputClothing = document.getElementById('file-input-clothing');
    const fileUploadAreaClothing = document.getElementById('fileUploadAreaClothing');
    const fileUploadTextClothing = document.getElementById('fileUploadTextClothing');

    fileInput.addEventListener('change', () => {
        handleFileInputChange(fileInput, fileUploadText, fileUploadArea, 'subject');
    });

    fileInputClothing.addEventListener('change', () => {
        handleFileInputChange(fileInputClothing, fileUploadTextClothing, fileUploadAreaClothing, 'clothing');
    });
}

// Initialize all animations and interactions
document.addEventListener('DOMContentLoaded', function() {
    setupScrollAnimations();
    setupFileInput();

    let ticking = false;
    window.addEventListener('scroll', () => {
        if (!ticking) {
            window.requestAnimationFrame(() => {
                updateScrollAnimations();
                handleScrollFadeIn();
                ticking = false;
            });
            ticking = true;
        }
    });
});

// -- image preview / URL display -------------------------------------------

function showImagePreview(file, type) {
    const reader = new FileReader();
    reader.onload = function(e) {
        let previewId = `preview-${type}`;
        let existingPreview = document.getElementById(previewId);
        
        if (existingPreview) {
            existingPreview.remove();
        }
        
        const preview = document.createElement('div');
        preview.id = previewId;
        preview.className = 'image-preview';
        preview.innerHTML = `
            <img src="${e.target.result}" alt="${type} preview" style="max-width: 100px; max-height: 100px; border-radius: 8px; margin-top: 10px; object-fit: cover;">
            <p style="font-size: 12px; color: #666; margin: 5px 0;">Preview</p>
        `;
        
        getUploadArea(type).appendChild(preview);
    };
    reader.readAsDataURL(file);
}

function hideImagePreview(type) {
    const previewId = `preview-${type}`;
    const existingPreview = document.getElementById(previewId);
    if (existingPreview) {
        existingPreview.remove();
    }
}

function showUploadedUrl(url, type) {
    console.log(`${type} image URL:`, url);
    
    const urlDisplay = document.createElement('div');
    urlDisplay.className = 'url-display';
    urlDisplay.innerHTML = `
        <p style="font-size: 11px; color: #007bff; margin: 5px 0; word-break: break-all; background: #f8f9fa; padding: 5px; border-radius: 4px;">
            <strong>Uploaded:</strong> <a href="${url}" target="_blank" style="color: #007bff;">${url.substring(0, 50)}...</a>
        </p>
    `;
    
    const uploadArea = getUploadArea(type);
    
    const existing = uploadArea.querySelector('.url-display');
    if (existing) existing.remove();
    
    uploadArea.appendChild(urlDisplay);
}

function getUploadedImageUrls() {
    return window.uploadedImages || {
        subjectImageUrl: null,
        clothingImageUrl: null
    };
}

function clearUploadedImages() {
    window.uploadedImages = {
        subjectImageUrl: null,
        clothingImageUrl: null
    };
    
    hideImagePreview('subject');
    hideImagePreview('clothing');
    
    const urlDisplays = document.querySelectorAll('.url-display');
    urlDisplays.forEach(display => display.remove());
}
