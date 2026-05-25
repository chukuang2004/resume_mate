#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PDF处理工具模块
提供PDF文字提取、图片提取和OCR识别功能
"""

import os
import io
import gc
from pathlib import Path
from typing import List, Tuple, Optional, Dict, Any
import logging

try:
    import fitz  # PyMuPDF
    PYMUPDF_AVAILABLE = True
except ImportError:
    PYMUPDF_AVAILABLE = False
    logging.warning("PyMuPDF not available, PDF processing will be limited")

try:
    import pytesseract
    from PIL import Image
    TESSERACT_AVAILABLE = True
except ImportError:
    TESSERACT_AVAILABLE = False
    logging.warning("pytesseract not available, OCR functionality will be disabled")

logger = logging.getLogger(__name__)

class PDFProcessor:
    """PDF处理器"""
    
    def __init__(self):
        """初始化PDF处理器"""
        if not PYMUPDF_AVAILABLE:
            raise ImportError("PyMuPDF is required for PDF processing")
        
        self.tesseract_available = TESSERACT_AVAILABLE
        if self.tesseract_available:
            logger.info("OCR functionality enabled")
        else:
            logger.warning("OCR functionality disabled - pytesseract not available")
    
    def extract_text(self, pdf_path: str) -> str:
        """
        从PDF中提取纯文本
        
        Args:
            pdf_path: PDF文件路径
            
        Returns:
            提取的文本内容
        """
        if not PYMUPDF_AVAILABLE:
            raise ImportError("PyMuPDF is required for PDF processing")
        
        try:
            pdf_file = fitz.open(pdf_path)
            text = ""
            
            for page_index in range(len(pdf_file)):
                page = pdf_file[page_index]
                page_text = page.get_text()
                if page_text.strip():
                    text += f"\n--- 第 {page_index + 1} 页 ---\n"
                    text += page_text
            
            pdf_file.close()
            logger.info(f"成功提取PDF文本，长度: {len(text)} 字符")
            return text.strip()
            
        except Exception as e:
            logger.error(f"PDF文本提取失败: {e}")
            raise
    
    def extract_images(self, pdf_path: str, output_dir: str = None) -> List[Dict[str, Any]]:
        """
        从PDF中提取图片
        
        Args:
            pdf_path: PDF文件路径
            output_dir: 图片保存目录，默认为PDF同目录下的images文件夹
            
        Returns:
            图片信息列表，每个元素包含文件路径、页面号、图片索引等信息
        """
        if not PYMUPDF_AVAILABLE:
            raise ImportError("PyMuPDF is required for PDF processing")
        
        try:
            pdf_file = fitz.open(pdf_path)
            
            # 设置输出目录
            if output_dir is None:
                pdf_dir = Path(pdf_path).parent
                output_dir = pdf_dir / "images"
            
            os.makedirs(output_dir, exist_ok=True)
            
            images_info = []
            image_count = 0
            
            for page_index in range(len(pdf_file)):
                page = pdf_file[page_index]
                image_list = page.get_images(full=True)
                
                for image_index, img in enumerate(image_list, 1):
                    try:
                        xref = img[0]
                        base_image = pdf_file.extract_image(xref)
                        image_bytes = base_image["image"]
                        image_ext = base_image["ext"]
                        
                        # 只保存较大的图片（至少1KB）
                        if len(image_bytes) > 1000:
                            image_filename = f"page_{page_index + 1}_image_{image_index}.{image_ext}"
                            image_path = os.path.join(output_dir, image_filename)
                            
                            with open(image_path, "wb") as image_file:
                                image_file.write(image_bytes)
                            
                            image_count += 1
                            
                            images_info.append({
                                "file_path": image_path,
                                "page_number": page_index + 1,
                                "image_index": image_index,
                                "file_size": len(image_bytes),
                                "file_extension": image_ext
                            })
                            
                            logger.debug(f"保存图片: {image_filename}")
                    
                    except Exception as e:
                        logger.warning(f"提取第{page_index + 1}页第{image_index}个图片失败: {e}")
                        continue
                
                # 强制垃圾回收，释放内存
                gc.collect()
            
            pdf_file.close()
            logger.info(f"成功提取 {image_count} 个图片到 {output_dir}")
            return images_info
            
        except Exception as e:
            logger.error(f"PDF图片提取失败: {e}")
            raise
    
    def ocr_image(self, image_path: str, lang: str = 'chi_sim+eng') -> str:
        """
        对图片进行OCR识别
        
        Args:
            image_path: 图片文件路径
            lang: OCR语言，默认为中文+英文
            
        Returns:
            OCR识别的文本
        """
        if not self.tesseract_available:
            logger.warning("OCR功能不可用，跳过图片识别")
            return ""
        
        try:
            image = Image.open(image_path)
            text = pytesseract.image_to_string(image, lang=lang)
            logger.debug(f"OCR识别完成，文本长度: {len(text)} 字符")
            return text.strip()
            
        except Exception as e:
            logger.error(f"OCR识别失败: {e}")
            return ""
    
    def extract_text_with_ocr(self, pdf_path: str, output_dir: str = None, 
                             ocr_lang: str = 'chi_sim+eng') -> Tuple[str, List[Dict[str, Any]]]:
        """
        提取PDF文本，包括图片的OCR识别
        
        Args:
            pdf_path: PDF文件路径
            output_dir: 图片保存目录
            ocr_lang: OCR语言设置
            
        Returns:
            (完整文本内容, 图片信息列表)
        """
        try:
            # 1. 提取纯文本
            text = self.extract_text(pdf_path)
            
            # 2. 提取图片
            images_info = self.extract_images(pdf_path, output_dir)
            
            # 3. 对图片进行OCR识别
            ocr_text = ""
            if images_info and self.tesseract_available:
                logger.info(f"开始对 {len(images_info)} 个图片进行OCR识别")
                
                for i, img_info in enumerate(images_info):
                    try:
                        img_text = self.ocr_image(img_info["file_path"], ocr_lang)
                        if img_text:
                            ocr_text += f"\n[第 {img_info['page_number']} 页图片OCR结果]\n"
                            ocr_text += img_text
                            
                            # 更新图片信息
                            images_info[i]["ocr_text"] = img_text
                            images_info[i]["ocr_length"] = len(img_text)
                        
                        # 释放内存
                        gc.collect()
                        
                    except Exception as e:
                        logger.warning(f"图片 {img_info['file_path']} OCR识别失败: {e}")
                        continue
            
            # 4. 合并文本
            full_text = text
            if ocr_text:
                full_text += "\n\n=== 图片OCR识别结果 ===\n"
                full_text += ocr_text
            
            logger.info(f"PDF处理完成，总文本长度: {len(full_text)} 字符")
            return full_text, images_info
            
        except Exception as e:
            logger.error(f"PDF处理失败: {e}")
            raise
    
    def get_pdf_info(self, pdf_path: str) -> Dict[str, Any]:
        """
        获取PDF基本信息
        
        Args:
            pdf_path: PDF文件路径
            
        Returns:
            PDF信息字典
        """
        if not PYMUPDF_AVAILABLE:
            raise ImportError("PyMuPDF is required for PDF processing")
        
        try:
            pdf_file = fitz.open(pdf_path)
            
            info = {
                "page_count": len(pdf_file),
                "file_size": os.path.getsize(pdf_path),
                "title": pdf_file.metadata.get("title", ""),
                "author": pdf_file.metadata.get("author", ""),
                "subject": pdf_file.metadata.get("subject", ""),
                "creator": pdf_file.metadata.get("creator", ""),
                "producer": pdf_file.metadata.get("producer", ""),
                "creation_date": pdf_file.metadata.get("creationDate", ""),
                "modification_date": pdf_file.metadata.get("modDate", "")
            }
            
            pdf_file.close()
            return info
            
        except Exception as e:
            logger.error(f"获取PDF信息失败: {e}")
            raise

try:
    pdf_processor = PDFProcessor()
except ImportError:
    pdf_processor = None
    logging.warning("PDFProcessor unavailable - PyMuPDF not installed")

def _require_processor() -> "PDFProcessor":
    if pdf_processor is None:
        raise ImportError("PyMuPDF is required for PDF processing. Run: pip install pymupdf")
    return pdf_processor

def extract_pdf_text(pdf_path: str) -> str:
    return _require_processor().extract_text(pdf_path)

def extract_pdf_images(pdf_path: str, output_dir: str = None) -> List[Dict[str, Any]]:
    return _require_processor().extract_images(pdf_path, output_dir)

def process_pdf_with_ocr(pdf_path: str, output_dir: str = None) -> Tuple[str, List[Dict[str, Any]]]:
    return _require_processor().extract_text_with_ocr(pdf_path, output_dir)

def get_pdf_metadata(pdf_path: str) -> Dict[str, Any]:
    return _require_processor().get_pdf_info(pdf_path)