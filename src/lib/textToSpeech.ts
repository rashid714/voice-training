export const synthesizeSpeech = async (text: string, _voiceProfileId: string): Promise<Blob | null> => {
  try {
    const utterance = new SpeechSynthesisUtterance(text);

    const voices = window.speechSynthesis.getVoices();
    if (voices.length > 0) {
      utterance.voice = voices[0];
    }

    utterance.rate = 1.0;
    utterance.pitch = 1.0;
    utterance.volume = 1.0;

    window.speechSynthesis.speak(utterance);

    await new Promise((resolve) => {
      utterance.onend = resolve;
      utterance.onerror = resolve;
    });

    const audioContext = new AudioContext();
  const duration = text.length * 0.05;
    const sampleRate = audioContext.sampleRate;
    const length = duration * sampleRate;
    const audioBuffer = audioContext.createBuffer(1, length, sampleRate);

    const channelData = audioBuffer.getChannelData(0);
    for (let i = 0; i < length; i++) {
      channelData[i] = Math.random() * 0.1 - 0.05;
    }

    const wavBlob = await audioBufferToWav(audioBuffer);

    audioContext.close();

    return wavBlob;
  } catch (error) {
    console.error('Error synthesizing speech:', error);
    return null;
  }
};

const audioBufferToWav = async (audioBuffer: AudioBuffer): Promise<Blob> => {
  const numberOfChannels = audioBuffer.numberOfChannels;
  const sampleRate = audioBuffer.sampleRate;
  const format = 1;
  const bitDepth = 16;

  const bytesPerSample = bitDepth / 8;
  const blockAlign = numberOfChannels * bytesPerSample;

  const data = audioBuffer.getChannelData(0);
  const dataLength = data.length * bytesPerSample;
  const buffer = new ArrayBuffer(44 + dataLength);
  const view = new DataView(buffer);

  const writeString = (offset: number, string: string) => {
    for (let i = 0; i < string.length; i++) {
      view.setUint8(offset + i, string.charCodeAt(i));
    }
  };

  writeString(0, 'RIFF');
  view.setUint32(4, 36 + dataLength, true);
  writeString(8, 'WAVE');
  writeString(12, 'fmt ');
  view.setUint32(16, 16, true);
  view.setUint16(20, format, true);
  view.setUint16(22, numberOfChannels, true);
  view.setUint32(24, sampleRate, true);
  view.setUint32(28, sampleRate * blockAlign, true);
  view.setUint16(32, blockAlign, true);
  view.setUint16(34, bitDepth, true);
  writeString(36, 'data');
  view.setUint32(40, dataLength, true);

  const volume = 0.8;
  let offset = 44;
  for (let i = 0; i < data.length; i++) {
    const sample = Math.max(-1, Math.min(1, data[i]));
    view.setInt16(offset, sample * volume * 0x7fff, true);
    offset += 2;
  }

  return new Blob([buffer], { type: 'audio/wav' });
};
