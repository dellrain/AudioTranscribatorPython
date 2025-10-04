#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Транскрибатор аудио в текст с выводом в DOCX/PDF
"""

import os
import sys
import argparse
from pathlib import Path
import whisper
from pydub import AudioSegment
from docx import Document
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from tqdm import tqdm
import tempfile
import shutil

from config import WHISPER_MODEL, CHUNK_LENGTH_MS, TEMP_DIR


class AudioTranscriber:
    def __init__(self, model_name=WHISPER_MODEL):
        """Инициализация транскрибатора"""
        print(f"Загружаю модель Whisper: {model_name}")
        self.model = whisper.load_model(model_name)
        self.temp_dir = Path(TEMP_DIR)
        
    def prepare_temp_dir(self):
        """Создание временной директории"""
        if self.temp_dir.exists():
            shutil.rmtree(self.temp_dir)
        self.temp_dir.mkdir(exist_ok=True)
        
    def split_audio(self, audio_path):
        """Разделение аудио на чанки"""
        print("Загружаю аудиофайл...")
        audio = AudioSegment.from_mp3(audio_path)
        
        chunks = []
        total_length = len(audio)
        
        print(f"Длительность аудио: {total_length / 1000 / 60:.1f} минут")
        print("Разделяю на чанки...")
        
        # Создаем список позиций для прогресс-бара
        positions = list(range(0, total_length, CHUNK_LENGTH_MS))
        
        for i in tqdm(positions, desc="Создаю чанки"):
            chunk = audio[i:i + CHUNK_LENGTH_MS]
            chunk_path = self.temp_dir / f"chunk_{i//1000:06d}.wav"
            chunk.export(chunk_path, format="wav")
            chunks.append(chunk_path)
            
        print(f"Создано {len(chunks)} чанков")
        return chunks
        
    def transcribe_chunks(self, chunks):
        """Транскрибация чанков"""
        transcriptions = []
        
        print("Начинаю транскрибацию...")
        for chunk_path in tqdm(chunks, desc="Обрабатываю чанки"):
            result = self.model.transcribe(str(chunk_path))
            transcriptions.append(result["text"])
            
        return transcriptions
        
    def save_to_txt(self, text, output_path):
        """Сохранение в TXT"""
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write("Транскрибация аудио\n")
            f.write("=" * 50 + "\n\n")
            f.write(text)
        print(f"Сохранено в TXT: {output_path}")
        
    def save_to_docx(self, text, output_path):
        """Сохранение в DOCX"""
        doc = Document()
        doc.add_heading('Транскрибация аудио', 0)
        
        # Разбиваем текст на абзацы
        paragraphs = text.split('\n')
        for paragraph in paragraphs:
            if paragraph.strip():
                doc.add_paragraph(paragraph.strip())
                
        doc.save(output_path)
        print(f"Сохранено в DOCX: {output_path}")
        
    def save_to_pdf(self, text, output_path):
        """Сохранение в PDF"""
        doc = SimpleDocTemplate(str(output_path), pagesize=A4)
        styles = getSampleStyleSheet()
        story = []
        
        # Заголовок
        title = Paragraph("Транскрибация аудио", styles['Title'])
        story.append(title)
        story.append(Spacer(1, 12))
        
        # Текст
        paragraphs = text.split('\n')
        for paragraph in paragraphs:
            if paragraph.strip():
                p = Paragraph(paragraph.strip(), styles['Normal'])
                story.append(p)
                story.append(Spacer(1, 6))
                
        doc.build(story)
        print(f"Сохранено в PDF: {output_path}")
            
    def cleanup(self):
        """Очистка временных файлов"""
        if self.temp_dir.exists():
            shutil.rmtree(self.temp_dir)
            
    def transcribe_file(self, input_path, output_format="docx"):
        """Основной метод транскрибации"""
        input_path = Path(input_path)
        
        if not input_path.exists():
            raise FileNotFoundError(f"Файл не найден: {input_path}")
            
        # Подготовка
        self.prepare_temp_dir()
        
        try:
            # Разделение на чанки
            chunks = self.split_audio(input_path)
            
            # Транскрибация
            transcriptions = self.transcribe_chunks(chunks)
            
            # Объединение текста
            full_text = "\n\n".join(transcriptions)
            
            # Сохранение
            output_path = input_path.with_suffix(f".{output_format}")
            
            if output_format.lower() == "txt":
                self.save_to_txt(full_text, output_path)
            elif output_format.lower() == "docx":
                self.save_to_docx(full_text, output_path)
            elif output_format.lower() == "pdf":
                self.save_to_pdf(full_text, output_path)
            else:
                raise ValueError(f"Неподдерживаемый формат: {output_format}")
                
            return output_path
            
        finally:
            self.cleanup()


def main():
    parser = argparse.ArgumentParser(description="Транскрибация аудио в текст")
    parser.add_argument("input", help="Путь к MP3 файлу")
    parser.add_argument("-f", "--format", choices=["txt", "docx", "pdf"], 
                       default="txt", help="Формат вывода")
    parser.add_argument("-m", "--model", default=WHISPER_MODEL,
                       choices=["tiny", "base", "small", "medium", "large"],
                       help="Модель Whisper")
    
    args = parser.parse_args()
    
    try:
        transcriber = AudioTranscriber(args.model)
        output_path = transcriber.transcribe_file(args.input, args.format)
        print(f"\nГотово! Результат сохранен: {output_path}")
        
    except Exception as e:
        print(f"Ошибка: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()