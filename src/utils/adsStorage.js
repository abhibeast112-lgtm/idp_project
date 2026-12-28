const DB_NAME = 'advit_ads_db';
const DB_VERSION = 1;
const STORE_NAME = 'ads';
const FALLBACK_KEY = 'advit_ads_fallback_v1';

function openDB() {
  return new Promise((resolve, reject) => {
    if (typeof indexedDB === 'undefined') {
      reject(new Error('IndexedDB is unavailable'));
      return;
    }

    const request = indexedDB.open(DB_NAME, DB_VERSION);

    request.onupgradeneeded = () => {
      const db = request.result;
      if (!db.objectStoreNames.contains(STORE_NAME)) {
        db.createObjectStore(STORE_NAME, { keyPath: 'id' });
      }
    };

    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error || new Error('Failed to open IndexedDB'));
  });
}

function readFallback() {
  try {
    const raw = localStorage.getItem(FALLBACK_KEY);
    return raw ? JSON.parse(raw) : [];
  } catch {
    return [];
  }
}

function writeFallback(ads) {
  try {
    localStorage.setItem(FALLBACK_KEY, JSON.stringify(ads));
  } catch {
    // Ignore storage quota issues in fallback mode
  }
}

export function fileToDataUrl(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result);
    reader.onerror = () => reject(reader.error || new Error('Failed to read file'));
    reader.readAsDataURL(file);
  });
}

export async function getAllAdsFromStorage() {
  try {
    const db = await openDB();
    return await new Promise((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, 'readonly');
      const store = tx.objectStore(STORE_NAME);
      const req = store.getAll();
      req.onsuccess = () => {
        const items = Array.isArray(req.result) ? req.result : [];
        items.sort((a, b) => new Date(b.uploadedAt) - new Date(a.uploadedAt));
        resolve(items);
      };
      req.onerror = () => reject(req.error);
    });
  } catch {
    const items = readFallback();
    items.sort((a, b) => new Date(b.uploadedAt) - new Date(a.uploadedAt));
    return items;
  }
}

export async function saveAdToStorage(ad) {
  try {
    const db = await openDB();
    await new Promise((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, 'readwrite');
      const store = tx.objectStore(STORE_NAME);
      store.put(ad);
      tx.oncomplete = () => resolve();
      tx.onerror = () => reject(tx.error);
    });
  } catch {
    let mediaDataUrl = ad.mediaDataUrl || '';
    if (!mediaDataUrl && ad.mediaBlob instanceof Blob) {
      try {
        mediaDataUrl = await fileToDataUrl(ad.mediaBlob);
      } catch {
        mediaDataUrl = '';
      }
    }
    const serializable = { ...ad, mediaDataUrl };
    delete serializable.mediaBlob;
    const items = readFallback().filter((item) => item.id !== ad.id);
    items.unshift(serializable);
    writeFallback(items);
  }
}

export async function deleteAdFromStorage(id) {
  try {
    const db = await openDB();
    await new Promise((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, 'readwrite');
      const store = tx.objectStore(STORE_NAME);
      store.delete(id);
      tx.oncomplete = () => resolve();
      tx.onerror = () => reject(tx.error);
    });
  } catch {
    const items = readFallback().filter((item) => item.id !== id);
    writeFallback(items);
  }
}

export function computeAdMetrics(reviews = []) {
  if (!reviews.length) {
    return {
      count: 0,
      avgOverall: null,
      avgEye: null,
      avgClarity: null,
    };
  }

  const totalOverall = reviews.reduce((sum, r) => sum + Number(r.overall || 0), 0);
  const totalEye = reviews.reduce((sum, r) => sum + Number(r.eye || 0), 0);
  const totalClarity = reviews.reduce((sum, r) => sum + Number(r.clarity || 0), 0);

  return {
    count: reviews.length,
    avgOverall: Number((totalOverall / reviews.length).toFixed(1)),
    avgEye: Number((totalEye / reviews.length).toFixed(1)),
    avgClarity: Number((totalClarity / reviews.length).toFixed(1)),
  };
}
