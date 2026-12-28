import { useState, useRef, useEffect, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import { BubbleButton } from '../BubbleButton';
import { useAds } from '../context/useAds';
import './UploadPage.css';

const CATEGORY_OPTIONS = [
  'Minimalist',
  'SaaS',
  'Fitness',
  'E-Commerce',
  'Food & Drink',
  'Tech',
  'Fashion',
  'Social Media',
];

function formatFileSize(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function fileNameToTitle(name) {
  return name
    .replace(/\.[^/.]+$/, '')
    .replace(/[_-]+/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();
}

export default function UploadPage() {
  const navigate = useNavigate();
  const { ads, uploadAd } = useAds();
  const fileInputRef = useRef(null);

  const [selectedFile, setSelectedFile] = useState(null);
  const [title, setTitle] = useState('');
  const [tag, setTag] = useState('Minimalist');
  const [description, setDescription] = useState('');
  const [isDragging, setIsDragging] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [lastUploaded, setLastUploaded] = useState(null);

  const previewUrl = useMemo(() => {
    if (!selectedFile) return '';
    return URL.createObjectURL(selectedFile);
  }, [selectedFile]);

  useEffect(() => {
    if (!previewUrl) return undefined;
    return () => {
      URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  const handleFilePick = (file) => {
    setError('');
    setLastUploaded(null);

    if (!file) return;

    if (!file.type.startsWith('image/') && !file.type.startsWith('video/')) {
      setError('Please select a valid image or video file (PNG, JPG, WebP, GIF, MP4, WebM).');
      return;
    }

    setSelectedFile(file);
    if (!title.trim()) {
      setTitle(fileNameToTitle(file.name));
    }
  };

  const handleInputChange = (event) => {
    const file = event.target.files?.[0];
    handleFilePick(file);
  };

  const handleDragOver = (event) => {
    event.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = (event) => {
    event.preventDefault();
    setIsDragging(false);
  };

  const handleDrop = (event) => {
    event.preventDefault();
    setIsDragging(false);
    const file = event.dataTransfer.files?.[0];
    handleFilePick(file);
  };

  const clearSelectedFile = () => {
    setSelectedFile(null);
    setError('');
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError('');

    if (!selectedFile) {
      setError('Please choose an advertisement file from your device first.');
      return;
    }

    const finalTitle = title.trim() || fileNameToTitle(selectedFile.name) || 'Untitled Advertisement';

    try {
      setIsSubmitting(true);
      const createdId = await uploadAd({
        file: selectedFile,
        title: finalTitle,
        tag,
        description,
      });

      setLastUploaded({ id: createdId, title: finalTitle });
      setSelectedFile(null);
      setTitle('');
      setDescription('');
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
    } catch {
      setError('Could not save your advertisement. Please try again with a smaller file.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const isVideo = selectedFile?.type.startsWith('video/');

  return (
    <main className="upload-page">
      <div className="upload-header">
        <h1>Upload your advertisement</h1>
        <p>Select an image or video from your system to publish it for reviews and track its ratings in History.</p>
      </div>

      {lastUploaded && (
        <div className="upload-success-banner" role="status">
          <div className="upload-success-text">
            <strong>&ldquo;{lastUploaded.title}&rdquo; uploaded!</strong>
            <span>It is now saved in your Upload History and ready for reviewers.</span>
          </div>
          <div className="upload-success-actions">
            <button
              type="button"
              className="inline-link-btn"
              onClick={() => navigate('/history')}
            >
              View in History
            </button>
            <button
              type="button"
              className="inline-link-btn secondary"
              onClick={() => navigate(`/review?adId=${encodeURIComponent(lastUploaded.id)}`)}
            >
              Review Now
            </button>
          </div>
        </div>
      )}

      <form className="upload-card" onSubmit={handleSubmit}>
        <input
          ref={fileInputRef}
          id="ad-file-input"
          type="file"
          accept="image/*,video/*"
          className="visually-hidden-file-input"
          onChange={handleInputChange}
        />

        {!selectedFile ? (
          <div
            className={`dropzone${isDragging ? ' dragging' : ''}`}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onDrop={handleDrop}
            onClick={() => fileInputRef.current?.click()}
            role="button"
            tabIndex={0}
            onKeyDown={(e) => {
              if (e.key === 'Enter' || e.key === ' ') {
                e.preventDefault();
                fileInputRef.current?.click();
              }
            }}
            aria-label="Upload advertisement file"
          >
            <div className="dropzone-icon" aria-hidden="true">
              ⬆
            </div>
            <p className="dropzone-title">
              Drag &amp; drop your ad file here, or <span>browse from your system</span>
            </p>
            <p className="dropzone-hint">Supports images (PNG, JPG, WebP, GIF) and videos (MP4, WebM)</p>
          </div>
        ) : (
          <div className="file-preview-box">
            <div className="file-preview-media">
              {isVideo ? (
                <video src={previewUrl} controls className="preview-media-el" />
              ) : (
                <img src={previewUrl} alt="Selected advertisement preview" className="preview-media-el" />
              )}
            </div>
            <div className="file-preview-meta">
              <div className="file-meta-info">
                <span className="file-name" title={selectedFile.name}>
                  {selectedFile.name}
                </span>
                <span className="file-size">
                  {isVideo ? 'Video' : 'Image'} &middot; {formatFileSize(selectedFile.size)}
                </span>
              </div>
              <div className="file-meta-actions">
                <button
                  type="button"
                  className="mini-btn"
                  onClick={() => fileInputRef.current?.click()}
                >
                  Change File
                </button>
                <button
                  type="button"
                  className="mini-btn danger"
                  onClick={clearSelectedFile}
                >
                  Remove
                </button>
              </div>
            </div>
          </div>
        )}

        <div className="upload-fields">
          <div className="form-group">
            <label htmlFor="ad-title">Advertisement Title</label>
            <input
              id="ad-title"
              type="text"
              placeholder="e.g., Summer Cold Brew Launch Banner"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              maxLength={100}
            />
          </div>

          <div className="form-group">
            <span id="ad-category-label" className="field-label">Category / Style</span>
            <div className="category-pills" role="group" aria-labelledby="ad-category-label">
              {CATEGORY_OPTIONS.map((option) => (
                <button
                  key={option}
                  type="button"
                  className={`category-pill${tag === option ? ' active' : ''}`}
                  onClick={() => setTag(option)}
                >
                  {option}
                </button>
              ))}
            </div>
          </div>

          <div className="form-group">
            <label htmlFor="ad-description">Notes for Reviewers (optional)</label>
            <textarea
              id="ad-description"
              rows={3}
              placeholder="Share target audience, campaign goal, or specific feedback you'd like..."
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              maxLength={400}
            />
          </div>
        </div>

        {error && (
          <p className="upload-error" role="alert">
            {error}
          </p>
        )}

        <div className="upload-actions">
          <BubbleButton
            type="submit"
            className="page-btn primary"
            disabled={isSubmitting}
          >
            {isSubmitting ? 'Uploading...' : 'Upload Advertisement'}
          </BubbleButton>
          <BubbleButton
            type="button"
            className="page-btn"
            onClick={() => navigate('/history')}
          >
            View Upload History ({ads.length})
          </BubbleButton>
          <BubbleButton
            type="button"
            className="page-btn"
            onClick={() => navigate('/')}
          >
            Back to Home
          </BubbleButton>
        </div>
      </form>
    </main>
  );
}
