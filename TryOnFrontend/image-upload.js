/**
 * Cloudinary Image Upload Service
 * Handles image uploads to Cloudinary and returns URLs
 */
class ImageUploadService {
    constructor() {
        this.config = window.IMAGE_UPLOAD_CONFIG || {};
        this.cloudinaryConfig = this.config.cloudinary || {};
        this.isConfigured = false;
        this.uploadedImages = {
            subjectImageUrl: null,
            clothingImageUrl: null
        };
        
        this.init();
    }

    init() {
        if (window.isCloudinaryConfigured && window.isCloudinaryConfigured()) {
            this.isConfigured = true;
            this.log('Cloudinary service initialized successfully');
        } else {
            this.log('Cloudinary not configured. Please update config.js with your credentials.');
        }
    }

    /**
     * Configure Cloudinary credentials programmatically
     */
    configureCloudinary(cloudName, uploadPreset) {
        this.cloudinaryConfig.cloudName = cloudName;
        this.cloudinaryConfig.uploadPreset = uploadPreset;
        this.cloudinaryConfig.enabled = true;
        this.isConfigured = true;
        this.log(`Cloudinary configured: ${cloudName}/${uploadPreset}`);
    }

    /**
     * Validate image file before upload
     */
    validateImageFile(file) {
        const validation = this.config.validation || {};
        
        const allowedTypes = validation.allowedTypes || ['image/jpeg', 'image/png', 'image/gif', 'image/webp'];
        if (!allowedTypes.includes(file.type)) {
            throw new Error(`Invalid file type. Allowed types: ${allowedTypes.join(', ')}`);
        }

        const maxSize = validation.maxFileSize || 10 * 1024 * 1024;
        if (file.size > maxSize) {
            throw new Error(`File too large. Maximum size: ${this.formatFileSize(maxSize)}`);
        }

        return true;
    }

    /**
     * Build FormData payload for Cloudinary upload
     */
    _buildFormData(file, type) {
        const formData = new FormData();
        formData.append('file', file);
        formData.append('upload_preset', this.cloudinaryConfig.uploadPreset);

        if (this.cloudinaryConfig.folder) {
            formData.append('folder', this.cloudinaryConfig.folder);
        }

        formData.append('tags', `tryon,${type},frontend-upload`);
        return formData;
    }

    /**
     * Build a normalized result object from Cloudinary response
     */
    _buildUploadResult(result, type) {
        return {
            url: result.secure_url,
            publicId: result.public_id,
            width: result.width,
            height: result.height,
            format: result.format,
            bytes: result.bytes,
            type: type
        };
    }

    /**
     * Store the uploaded URL by image type
     */
    _storeUploadedUrl(url, type) {
        if (type === 'subject') {
            this.uploadedImages.subjectImageUrl = url;
        } else if (type === 'clothing') {
            this.uploadedImages.clothingImageUrl = url;
        }
    }

    /**
     * Cloudinary upload URL
     */
    _getUploadUrl() {
        return `https://api.cloudinary.com/v1_1/${this.cloudinaryConfig.cloudName}/image/upload`;
    }

    /**
     * Upload image to Cloudinary
     */
    async uploadImage(file, type = 'image') {
        try {
            this.validateImageFile(file);

            if (!this.isConfigured) {
                throw new Error('Cloudinary not configured. Please set up your credentials in config.js');
            }

            this.log(`Starting upload for ${type}:`, file.name);

            const formData = this._buildFormData(file, type);

            if (this.cloudinaryConfig.transformation) {
                const transformation = this.cloudinaryConfig.transformation;
                if (transformation.quality) {
                    formData.append('quality', transformation.quality);
                }
                if (transformation.fetch_format) {
                    formData.append('fetch_format', transformation.fetch_format);
                }
            }

            const response = await fetch(this._getUploadUrl(), {
                method: 'POST',
                body: formData
            });

            if (!response.ok) {
                const errorData = await response.json().catch(() => ({}));
                throw new Error(`Upload failed: ${errorData.error?.message || response.statusText}`);
            }

            const result = await response.json();

            this._storeUploadedUrl(result.secure_url, type);
            this.log(`Upload successful for ${type}:`, result.secure_url);

            return this._buildUploadResult(result, type);

        } catch (error) {
            this.logError(`Upload failed for ${type}:`, error);
            throw error;
        }
    }

    /**
     * Upload image with progress tracking
     */
    async uploadImageWithProgress(file, type = 'image', onProgress = null) {
        try {
            this.validateImageFile(file);

            if (!this.isConfigured) {
                throw new Error('Cloudinary not configured. Please set up your credentials in config.js');
            }

            return new Promise((resolve, reject) => {
                const formData = this._buildFormData(file, type);

                const xhr = new XMLHttpRequest();
                
                xhr.upload.addEventListener('progress', (e) => {
                    if (e.lengthComputable && onProgress) {
                        const percentComplete = (e.loaded / e.total) * 100;
                        onProgress(percentComplete, e.loaded, e.total);
                    }
                });

                xhr.addEventListener('load', () => {
                    if (xhr.status === 200) {
                        try {
                            const result = JSON.parse(xhr.responseText);
                            
                            this._storeUploadedUrl(result.secure_url, type);
                            this.log(`Upload successful for ${type}:`, result.secure_url);

                            resolve(this._buildUploadResult(result, type));
                        } catch (parseError) {
                            reject(new Error('Failed to parse upload response'));
                        }
                    } else {
                        reject(new Error(`Upload failed with status: ${xhr.status}`));
                    }
                });

                xhr.addEventListener('error', () => {
                    reject(new Error('Upload failed due to network error'));
                });

                xhr.open('POST', this._getUploadUrl());
                xhr.send(formData);
            });

        } catch (error) {
            this.logError(`Upload failed for ${type}:`, error);
            throw error;
        }
    }

    /**
     * Get uploaded image URLs
     */
    getUploadedUrls() {
        return { ...this.uploadedImages };
    }

    /**
     * Clear uploaded images
     */
    clearUploadedImages() {
        this.uploadedImages = {
            subjectImageUrl: null,
            clothingImageUrl: null
        };
        this.log('Uploaded images cleared');
    }

    /**
     * Generate optimized URL with transformations
     */
    getOptimizedUrl(publicId, options = {}) {
        if (!this.isConfigured) {
            throw new Error('Cloudinary not configured');
        }

        const baseUrl = `https://res.cloudinary.com/${this.cloudinaryConfig.cloudName}/image/upload`;
        
        const transformations = [];
        
        if (options.width) transformations.push(`w_${options.width}`);
        if (options.height) transformations.push(`h_${options.height}`);
        if (options.crop) transformations.push(`c_${options.crop}`);
        if (options.quality) transformations.push(`q_${options.quality}`);
        if (options.format) transformations.push(`f_${options.format}`);
        
        const transformString = transformations.length > 0 ? transformations.join(',') + '/' : '';
        
        return `${baseUrl}/${transformString}${publicId}`;
    }

    /**
     * Utility functions
     */
    formatFileSize(bytes) {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    }

    log(...args) {
        if (this.config.debug?.enabled && this.config.debug?.logUploads) {
            console.log('[ImageUploadService]', ...args);
        }
    }

    logError(...args) {
        if (this.config.debug?.enabled && this.config.debug?.logErrors) {
            console.error('[ImageUploadService]', ...args);
        }
    }
}

// Make service available globally
window.ImageUploadService = ImageUploadService;
