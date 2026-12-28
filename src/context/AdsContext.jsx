import { useState, useEffect, useCallback, useRef } from 'react';
import {
  getAllAdsFromStorage,
  saveAdToStorage,
  deleteAdFromStorage,
  fileToDataUrl,
} from '../utils/adsStorage';
import { AdsContext } from './useAds';

const SYNC_CHANNEL_NAME = 'advit_ads_sync_v1';

function generateId(prefix) {
  if (typeof crypto !== 'undefined' && crypto.randomUUID) {
    return `${prefix}_${crypto.randomUUID()}`;
  }
  return `${prefix}_${Date.now()}_${Math.random().toString(36).slice(2, 9)}`;
}

export function AdsProvider({ children }) {
  const [ads, setAds] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const objectUrlMapRef = useRef(new Map());
  const channelRef = useRef(null);

  const hydrateAds = useCallback((rawAds) => {
    const activeIds = new Set(rawAds.map((ad) => ad.id));

    for (const [id, url] of objectUrlMapRef.current.entries()) {
      if (!activeIds.has(id)) {
        URL.revokeObjectURL(url);
        objectUrlMapRef.current.delete(id);
      }
    }

    return rawAds.map((ad) => {
      let mediaUrl = ad.mediaDataUrl || '';
      if (ad.mediaBlob instanceof Blob) {
        if (!objectUrlMapRef.current.has(ad.id)) {
          objectUrlMapRef.current.set(ad.id, URL.createObjectURL(ad.mediaBlob));
        }
        mediaUrl = objectUrlMapRef.current.get(ad.id);
      }
      return {
        ...ad,
        reviews: Array.isArray(ad.reviews) ? ad.reviews : [],
        mediaUrl,
      };
    });
  }, []);

  const refreshAds = useCallback(async () => {
    const stored = await getAllAdsFromStorage();
    setAds(hydrateAds(stored));
    setIsLoading(false);
  }, [hydrateAds]);

  const notifyOtherTabs = useCallback(() => {
    try {
      channelRef.current?.postMessage({ type: 'ADS_UPDATED', timestamp: Date.now() });
    } catch {
      // Ignore BroadcastChannel errors
    }
  }, []);

  useEffect(() => {
    let active = true;
    const urlMap = objectUrlMapRef.current;

    getAllAdsFromStorage().then((stored) => {
      if (!active) return;
      setAds(hydrateAds(stored));
      setIsLoading(false);
    });

    if (typeof BroadcastChannel !== 'undefined') {
      const channel = new BroadcastChannel(SYNC_CHANNEL_NAME);
      channelRef.current = channel;
      channel.onmessage = (event) => {
        if (event.data?.type === 'ADS_UPDATED') {
          refreshAds();
        }
      };
    }

    return () => {
      active = false;
      channelRef.current?.close();
      channelRef.current = null;
      for (const url of urlMap.values()) {
        URL.revokeObjectURL(url);
      }
      urlMap.clear();
    };
  }, [hydrateAds, refreshAds]);

  const uploadAd = useCallback(
    async ({ file, title, tag, description }) => {
      const id = generateId('ad');
      const isVideo = file.type.startsWith('video/');
      const mediaType = isVideo ? 'video' : 'image';

      let mediaDataUrl = '';
      if (typeof indexedDB === 'undefined') {
        mediaDataUrl = await fileToDataUrl(file);
      }

      const record = {
        id,
        title: title.trim(),
        tag: tag.trim() || 'General',
        description: description.trim(),
        fileName: file.name,
        fileSize: file.size,
        mimeType: file.type,
        mediaType,
        mediaBlob: file,
        mediaDataUrl,
        uploadedAt: new Date().toISOString(),
        reviews: [],
      };

      await saveAdToStorage(record);
      await refreshAds();
      notifyOtherTabs();
      return id;
    },
    [refreshAds, notifyOtherTabs]
  );

  const addReview = useCallback(
    async (adId, { reviewerName, overall, eye, clarity, comment }) => {
      const stored = await getAllAdsFromStorage();
      const target = stored.find((ad) => ad.id === adId);
      if (!target) {
        throw new Error('Advertisement not found');
      }

      const newReview = {
        id: generateId('rev'),
        reviewerName: reviewerName.trim() || 'Anonymous Reviewer',
        overall: Number(overall),
        eye: Number(eye),
        clarity: Number(clarity),
        comment: comment.trim(),
        createdAt: new Date().toISOString(),
      };

      const updated = {
        ...target,
        reviews: [newReview, ...(Array.isArray(target.reviews) ? target.reviews : [])],
      };

      await saveAdToStorage(updated);
      await refreshAds();
      notifyOtherTabs();
      return newReview;
    },
    [refreshAds, notifyOtherTabs]
  );

  const deleteAd = useCallback(
    async (adId) => {
      await deleteAdFromStorage(adId);
      if (objectUrlMapRef.current.has(adId)) {
        URL.revokeObjectURL(objectUrlMapRef.current.get(adId));
        objectUrlMapRef.current.delete(adId);
      }
      await refreshAds();
      notifyOtherTabs();
    },
    [refreshAds, notifyOtherTabs]
  );

  return (
    <AdsContext.Provider
      value={{
        ads,
        isLoading,
        uploadAd,
        addReview,
        deleteAd,
      }}
    >
      {children}
    </AdsContext.Provider>
  );
}
