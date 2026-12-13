// A hint to recheck the current session, never a source of entitlement.
const listeners = new Set<(userId: number) => void>();

export function invalidateSubscription(userId: number) {
  for (const listener of listeners) listener(userId);
}

export function onSubscriptionInvalidated(listener: (userId: number) => void) {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}
