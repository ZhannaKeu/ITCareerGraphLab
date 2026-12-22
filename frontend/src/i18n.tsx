import { useSyncExternalStore } from 'react'

/** Interface language. Research data (skill/course names, CSV/JSON exports) is never translated. */
export type Lang = 'ru' | 'en'
export const LANGUAGES: Lang[] = ['ru', 'en']
const STORAGE_KEY = 'itcgl.language'
const listeners = new Set<() => void>()

function stored(): Lang {
  try {
    const value = window.localStorage.getItem(STORAGE_KEY)
    return value === 'en' || value === 'ru' ? value : 'ru'
  } catch {
    return 'ru'
  }
}

let current: Lang = typeof window === 'undefined' ? 'ru' : stored()
if (typeof document !== 'undefined') document.documentElement.lang = current

export function getLang(): Lang {
  return current
}

export function setLang(next: Lang) {
  if (next === current) return
  current = next
  try { window.localStorage.setItem(STORAGE_KEY, next) } catch { /* preference only; ignore unavailable storage */ }
  document.documentElement.lang = next
  listeners.forEach(listener => listener())
}

function subscribe(listener: () => void) {
  listeners.add(listener)
  return () => { listeners.delete(listener) }
}

/** Subscribe a component to language changes (re-renders on switch, keeps component state). */
export function useLang(): Lang {
  return useSyncExternalStore(subscribe, getLang, getLang)
}

/** Bilingual text kept side by side: tr('Русский', 'English'). Reads the current language at call time. */
export function tr(ru: string, en: string): string {
  return current === 'en' ? en : ru
}

/** Russian plural form helper for counts; English uses singular for 1. */
export function plural(n: number, ru: [string, string, string], en: [string, string]): string {
  if (current === 'en') return n === 1 ? en[0] : en[1]
  const mod10 = n % 10, mod100 = n % 100
  if (mod10 === 1 && mod100 !== 11) return ru[0]
  if (mod10 >= 2 && mod10 <= 4 && (mod100 < 12 || mod100 > 14)) return ru[1]
  return ru[2]
}

export function LanguageSwitch() {
  const lang = useLang()
  return <div className="language-switch" role="group" aria-label={tr('Язык интерфейса', 'Interface language')}>
    {LANGUAGES.map(code => <button key={code} type="button" lang={code} aria-pressed={lang === code}
      className={lang === code ? 'selected' : ''} onClick={() => setLang(code)}>{code.toUpperCase()}</button>)}
  </div>
}

/** Test helper: reset language without touching storage listeners' registration. */
export function __resetLangForTests(lang: Lang = 'ru') {
  current = lang
  try { window.localStorage.removeItem(STORAGE_KEY) } catch { /* ignore */ }
  document.documentElement.lang = lang
  listeners.forEach(listener => listener())
}
