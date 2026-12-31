import { useState, useRef, useEffect, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import { BubbleButton } from '../BubbleButton';
import { api } from '../api';
import { useAuth } from '../context/useAuth';
import './UploadPage.css';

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
  const { user, setBalance } = useAuth();
  const [meta, setMeta] = useState(null);
  const fileInputRef = useRef(null);

  const [selectedFile, setSelectedFile] = useState(null);
  const [title, setTitle] = useState('');
  const [tag, setTag] = useState('');
  const [copyText, setCopyText] = useState('');
  const [audience, setAudience] = useState('');
  const [isDragging, setIsDragging] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [lastUploaded, setLastUploaded] = useState(null);

  useEffect(() => {
    api('/meta').then(setMeta).catch((err) => setError(err.message));
  }, []);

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

    if (!file.type.startsWith('image/')) {
      setError('Please select a valid image file (PNG, JPG, WebP or GIF).');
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

    if (!tag) {
      setError('Please choose a category.');
      return;
    }

    const finalTitle = title.trim() || fileNameToTitle(selectedFile.name) || 'Untitled Advertisement';
    const form = new FormData();
    form.append('image', selectedFile);
    form.append('title', finalTitle.slice(0, 100));
    form.append('category', tag);
    form.append('copy_text', copyText);
    form.append('declared_audience', audience);

    try {
      setIsSubmitting(true);
      const ad = await api('/ads', { method: 'POST', form });
      setBalance(user.token_balance - meta.post_ad_cost);
      setLastUploaded({ title: finalTitle, status: ad.status });
      setSelectedFile(null);
      setTitle('');
      setCopyText('');
      setAudience('');
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setIsSubmitting(false);
    }
  };

  const canAfford = meta && user.token_balance >= meta.post_ad_cost;

  return (
    <main className="upload-page">
      <div className="upload-header">
        <h1>Upload your advertisement</h1>
        <p>Select an image to publish it for reviews. Posting an ad costs {meta?.post_ad_cost ?? '...'} tokens; you have {user.token_balance}.</p>
      </div>

      {lastUploaded && (
        <div className="upload-success-banner" role="status">
          <div className="upload-success-text">
            <strong>&ldquo;{lastUploaded.title}&rdquo; uploaded!</strong>
            <span>
              {lastUploaded.status === 'live'
                ? 'It is now live and will appear in review sets.'
                : 'It is waiting for a teammate to check it before it goes live.'}
            </span>
          </div>
          <div className="upload-success-actions">
            <button
              type="button"
              className="inline-link-btn"
              onClick={() => navigate('/history')}
            >
              View in History
            </button>
          </div>
        </div>
      )}

      <form className="upload-card" onSubmit={handleSubmit}>
        <input
          ref={fileInputRef}
          id="ad-file-input"
          type="file"
          accept="image/png,image/jpeg,image/webp,image/gif"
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
            <p className="dropzone-hint">PNG, JPG, WebP or GIF, up to 5 MB</p>
          </div>
        ) : (
          <div className="file-preview-box">
            <div className="file-preview-media">
              <img src={previewUrl} alt="Selected advertisement preview" className="preview-media-el" />
            </div>
            <div className="file-preview-meta">
              <div className="file-meta-info">
                <span className="file-name" title={selectedFile.name}>
                  {selectedFile.name}
                </span>
                <span className="file-size">
                  {formatFileSize(selectedFile.size)}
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
            <span id="ad-category-label" className="field-label">Product Category</span>
            <div className="category-pills" role="group" aria-labelledby="ad-category-label">
              {(meta?.categories ?? []).map((option) => (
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
            <label htmlFor="ad-copy">Ad Text (optional)</label>
            <textarea
              id="ad-copy"
              rows={3}
              placeholder="The headline and body text of the ad"
              value={copyText}
              onChange={(e) => setCopyText(e.target.value)}
              maxLength={1000}
            />
          </div>

          <div className="form-group">
            <label htmlFor="ad-audience">Target Audience (optional)</label>
            <input
              id="ad-audience"
              type="text"
              placeholder="e.g., college students who drink coffee"
              value={audience}
              onChange={(e) => setAudience(e.target.value)}
              maxLength={200}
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
            disabled={isSubmitting || !canAfford}
          >
            {isSubmitting ? 'Uploading...' : meta && !canAfford ? 'Not enough tokens' : 'Upload Advertisement'}
          </BubbleButton>
          <BubbleButton
            type="button"
            className="page-btn"
            onClick={() => navigate('/history')}
          >
            View Upload History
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
