#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Транскрибатор с разбивкой на чанки через ffmpeg
"""

import sys
import argparse
import subprocess
import os
import tempfile
import shutil
from pathlib import Path
import whisper
from tqdm import tqdm

def get_audio_duration(audio_path):
    """Получение длительности аудио через ffprobe"""
    try:
        cmd = [
            'ffprobe', '-v', 'quiet', '-show_entries', 
            'format=duration', '-of', 'csv=p=0', str(audio_path)
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        return float(result.stdout.strip())
    except:
        return None

def split_audio_ffmpeg(audio_path, chunk_duration=30):
    """Разбивка аудио на чанки через ffmpeg"""
    temp_dir = Path(tempfile.mkdtemp())
    chunks = []
    
    duration = get_audio_duration(audio_path)
    if not duration:
        print("Не удалось определить длительность файла")
        return []
    
    print(f"Длительность аудио: {duration/60:.1f} минут")
    print("Разбиваю на чанки...")
    
    chunk_count = int(duration // chunk_duration) + 1
    
    for i in range(chunk_count):
        start_time = i * chunk_duration
        chunk_path = temp_dir / f"chunk_{i:04d}.wav"
        
        cmd = [
            'ffmpeg', '-i', str(audio_path),
            '-ss', str(start_time),
            '-t', str(chunk_duration),
            '-acodec', 'pcm_s16le',
            '-ar', '16000',
            '-ac', '1',
            '-y',
            str(chunk_path)
        ]
        
        result = subprocess.run(cmd, capture_output=True)
        if result.returncode == 0 and chunk_path.exists():
            chunks.append(chunk_path)
    
    return chunks, temp_dir

def transcribe_chunks(chunks, model_name="tiny"):
    """Транскрибация чанков"""
    print(f"Загружаю модель Whisper: {model_name}")
    model = whisper.load_model(model_name)
    
    transcriptions = []
    
    print("Начинаю транскрибацию чанков...")
    for chunk_path in tqdm(chunks, desc="Обрабатываю"):
        try:
            result = model.transcribe(
                str(chunk_path),
                fp16=False,
                temperature=0.0,
                condition_on_previous_text=False
            )
            text = result["text"].strip()
            if text:
                transcriptions.append(text)
        except Exception as e:
            print(f"Ошибка при обработке {chunk_path}: {e}")
    
    return transcriptions

def main():
    parser = argparse.ArgumentParser(description="Транскрибация длинных аудио через чанки")
    parser.add_argument("input", help="Путь к аудио файлу")
    parser.add_argument("-m", "--model", default="tiny",
                       choices=["tiny", "base", "small", "medium", "large"],
                       help="Модель Whisper")
    parser.add_argument("-c", "--chunk", type=int, default=30,
                       help="Длительность чанка в секундах")
    
    args = parser.parse_args()
    
    # Проверка ffmpeg
    try:
        subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True)
    except:
        print("Ошибка: ffmpeg не найден. Установите ffmpeg для работы программы.")
        sys.exit(1)
    
    try:
        # Разбивка на чанки
        chunks, temp_dir = split_audio_ffmpeg(args.input, args.chunk)
        
        if not chunks:
            print("Не удалось создать чанки")
            sys.exit(1)
        
        # Транскрибация
        transcriptions = transcribe_chunks(chunks, args.model)
        
        # Сохранение результата
        output_path = Path(args.input).with_suffix('.txt')
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write("Транскрибация аудио\n")
            f.write("=" * 50 + "\n\n")
            f.write("\n\n".join(transcriptions))
        
        print(f"\nГотово! Результат сохранен: {output_path}")
        
        # Очистка временных файлов
        shutil.rmtree(temp_dir)
        
    except Exception as e:
        print(f"Ошибка: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()