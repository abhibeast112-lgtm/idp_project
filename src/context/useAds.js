import { createContext, useContext } from 'react';

export const AdsContext = createContext(null);

export function useAds() {
  const ctx = useContext(AdsContext);
  if (!ctx) {
    throw new Error('useAds must be used inside an AdsProvider');
  }
  return ctx;
}
