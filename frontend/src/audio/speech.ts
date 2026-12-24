import { speak } from '../services/api';

export async function speakResponse(text: string, voice: string, onFallback: (reason: string) => void): Promise<void> {
  try {
    await speak(text, voice);
  } catch (reason) {
    const message = reason instanceof Error ? reason.message : 'Local speech is unavailable';
    if ('speechSynthesis' in window) {
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.lang = 'en-GB';
      utterance.rate = 0.95;
      const britishVoice = window.speechSynthesis.getVoices().find((item) => item.lang === 'en-GB' && /male|daniel|arthur/i.test(item.name)) || window.speechSynthesis.getVoices().find((item) => item.lang === 'en-GB');
      if (britishVoice) utterance.voice = britishVoice;
      window.speechSynthesis.speak(utterance);
      onFallback(`${message}. Using the browser speech fallback.`);
      return;
    }
    onFallback(message);
  }
}
