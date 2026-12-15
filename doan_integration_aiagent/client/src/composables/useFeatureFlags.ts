export function useFeatureFlags() {
  const staffModuleEnabled = import.meta.env.VITE_FEATURE_STAFF_MODULE === 'true'
  return { staffModuleEnabled }
}
