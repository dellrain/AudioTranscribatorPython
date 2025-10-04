#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Простой транскрибатор без pydub
"""

import sys
import argparse
from pathlib import Path
import whisper
from docx import Document
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer

from config import WHISPER_MODEL


class SimpleTranscriber:
    def __init__(self, model_name=WHISPER_MODEL):
        """Инициализация транскрибатора"""
        print(f"Загружаю модель Whisper: {model_name}")
        self.model = whisper.load_model(model_name)
        
    def transcribe_audio(self, audio_path):
        """Транскрибация аудио файла"""
        print("Начинаю транскрибацию...")
        print("Это может занять время для длинных файлов...")
        
        # Whisper автоматически разбивает длинные файлы
        result = self.model.transcribe(str(audio_path), verbose=True)
        return result["text"]
        
    def save_to_docx(self, text, output_path):
        """Сохранение в DOCX"""
        doc = Document()
        doc.add_heading('Транскрибация аудио', 0)
        
        # Разбиваем текст на абзацы по предложениям
        sentences = text.split('. ')
        current_paragraph = ""
        
        for sentence in sentences:
            sentence = sentence.strip()
            if sentence:
                # Добавляем точку если её нет
                if not sentence.endswith('.') and not sentence.endswith('!') and not sentence.endswith('?'):
                    sentence += '.'
                
                # Если абзац становится слишком длинным, создаем новый
                if len(current_paragraph) + len(sentence) > 500:
                    if current_paragraph:
                        doc.add_paragraph(current_paragraph.strip())
                    current_paragraph = sentence + " "
                else:
                    current_paragraph += sentence + " "
        
        # Добавляем последний абзац
        if current_paragraph.strip():
            doc.add_paragraph(current_paragraph.strip())
                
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
        
        # Разбиваем текст на абзацы
        sentences = text.split('. ')
        current_paragraph = ""
        
        for sentence in sentences:
            sentence = sentence.strip()
            if sentence:
                if not sentence.endswith('.') and not sentence.endswith('!') and not sentence.endswith('?'):
                    sentence += '.'
                
                if len(current_paragraph) + len(sentence) > 500:
                    if current_paragraph:
                        p = Paragraph(current_paragraph.strip(), styles['Normal'])
                        story.append(p)
                        story.append(Spacer(1, 6))
                    current_paragraph = sentence + " "
                else:
                    current_paragraph += sentence + " "
        
        # Добавляем последний абзац
        if current_paragraph.strip():
            p = Paragraph(current_paragraph.strip(), styles['Normal'])
            story.append(p)
                
        doc.build(story)
        print(f"Сохранено в PDF: {output_path}")
            
    def transcribe_file(self, input_path, output_format="docx"):
        """Основной метод транскрибации"""
        input_path = Path(input_path)
        
        if not input_path.exists():
            raise FileNotFoundError(f"Файл не найден: {input_path}")
            
        # Транскрибация
        text = self.transcribe_audio(input_path)
        
        # Сохранение
        output_path = input_path.with_suffix(f".{output_format}")
        
        if output_format.lower() == "docx":
            self.save_to_docx(text, output_path)
        elif output_format.lower() == "pdf":
            self.save_to_pdf(text, output_path)
        else:
            raise ValueError(f"Неподдерживаемый формат: {output_format}")
            
        return output_path


def main():
    parser = argparse.ArgumentParser(description="Простая транскрибация аудио в текст")
    parser.add_argument("input", help="Путь к MP3 файлу")
    parser.add_argument("-f", "--format", choices=["docx", "pdf"], 
                       default="docx", help="Формат вывода")
    parser.add_argument("-m", "--model", default=WHISPER_MODEL,
                       choices=["tiny", "base", "small", "medium", "large"],
                       help="Модель Whisper")
    
    args = parser.parse_args()
    
    try:
        transcriber = SimpleTranscriber(args.model)
        output_path = transcriber.transcribe_file(args.input, args.format)
        print(f"\nГотово! Результат сохранен: {output_path}")
        
    except Exception as e:
        print(f"Ошибка: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()