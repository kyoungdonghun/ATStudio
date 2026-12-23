import { audioDownloadsPaused } from '@/config/appMode';
import { localBuyerBlocked } from '@/config/storefront';
import { useAuthStore } from '@/store/authStore';

export function useAudioDownloadsPaused() {
  const buyerBlocked = useAuthStore(localBuyerBlocked);
  return audioDownloadsPaused() || buyerBlocked;
}
