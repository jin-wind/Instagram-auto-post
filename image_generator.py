"""
Image Generator Module
Converts text content into images with custom backgrounds
"""

from PIL import Image, ImageDraw, ImageFont
import os
import subprocess
import tempfile


ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_FONTS_DIR = os.path.join(ROOT_DIR, "assets", "fonts")

# Try to import PIL feature checks
try:
    from PIL import features
    if not features.check_codec('jpg'):
        pass
except ImportError:
    pass


class ImageGenerator:
    """
    Generate images with text content on custom backgrounds.
    """
    
    def __init__(self, width=1080, height=1080, bg_color="#ffffff", 
                 text_color="#000000", font_size=48, font_path=None, smart_font_selection=True):
        """
        Initialize the image generator
        
        Args:
            width: Image width in pixels
            height: Image height in pixels
            bg_color: Background color (hex or RGB tuple)
            text_color: Text color (hex or RGB tuple)
            font_size: Font size for the text
            font_path: Path to custom font file (TTF), uses default if None
                      Can be a single font or will auto-detect based on content
        """
        self.width = width
        self.height = height
        self.bg_color = bg_color
        self.text_color = text_color
        self.font_size = font_size
        self.font_path = font_path
        self.smart_font_selection = smart_font_selection
        
        # Candidate fonts for different content types
        self.text_font = font_path if font_path else os.path.join(ASSETS_FONTS_DIR, "MiSans-Demibold.ttf")  # For Chinese/English

    def _resolve_font_path(self, path):
        """Resolve a font path against common project locations."""
        if not path:
            return None

        # Absolute path
        if os.path.isabs(path):
            return path

        # Relative to repo root
        root_candidate = os.path.join(ROOT_DIR, path)
        if os.path.exists(root_candidate):
            return root_candidate

        # Relative to assets/fonts
        assets_candidate = os.path.join(ASSETS_FONTS_DIR, path)
        if os.path.exists(assets_candidate):
            return assets_candidate

        # As-is (best effort)
        return path
    
    def _get_font_with_size(self, size):
        """Get font with specific size"""
        try:
            if self.font_path:
                resolved = self._resolve_font_path(self.font_path)
                if resolved and os.path.exists(resolved):
                    return ImageFont.truetype(resolved, size)
            
            # Try to find a suitable system font
            font_paths = [
                "/System/Library/Fonts/MiSans-Demibold.ttf",  # MiSans font
            ]
            
            for font_path in font_paths:
                if os.path.exists(font_path):
                    try:
                        return ImageFont.truetype(font_path, size)
                    except Exception as e:
                        continue
            
            return ImageFont.load_default()
        except Exception as e:
            return ImageFont.load_default()
    
    def _calculate_optimal_font_size(self, text, max_width, max_height, min_font_size=10):
        """
        Calculate optimal font size to fit text in the available space
        
        Args:
            text: Text to measure
            max_width: Maximum width available (in pixels)
            max_height: Maximum height available (in pixels)
            min_font_size: Minimum font size to try
            
        Returns:
            Optimal font size
        """
        padding = 60
        available_width = max_width - (2 * padding)
        available_height = max_height - (2 * padding)
        
        # Use the configured font_size as starting max, capped at 120 for safety
        max_font_size = min(self.font_size, 120)
        
        # Binary search for optimal font size
        optimal_size = min_font_size
        
        for size in range(max_font_size, min_font_size - 1, -1):
            font = self._get_font_with_size(size)
            lines = self._wrap_text(text, font, available_width)
            
            # Calculate total height
            line_heights = []
            for line in lines:
                bbox = font.getbbox(line if line else ' ')
                line_heights.append(bbox[3] - bbox[1])
            
            line_spacing = 10
            total_height = sum(line_heights) + (line_spacing * max(0, len(lines) - 1))
            
            # Check if it fits
            if total_height <= available_height:
                optimal_size = size
                break
        
        return optimal_size
    
    def _wrap_text(self, text, font, max_width):
        """
        Wrap text to fit within max_width
        Handles both English and Chinese/CJK characters
        
        Args:
            text: Text to wrap
            font: Font object to use for measuring
            max_width: Maximum width in pixels
            
        Returns:
            List of text lines
        """
        lines = []
        paragraphs = text.split('\n')
        
        for paragraph in paragraphs:
            if not paragraph.strip():
                lines.append('')
                continue
            
            # Check if paragraph contains CJK characters
            has_cjk = any('\u4e00' <= char <= '\u9fff' or  # CJK Unified Ideographs
                         '\u3400' <= char <= '\u4dbf' or  # CJK Extension A
                         '\u3040' <= char <= '\u309f' or  # Hiragana
                         '\u30a0' <= char <= '\u30ff'     # Katakana
                         for char in paragraph)
            
            if has_cjk:
                # For CJK text, wrap character by character since there are no spaces
                current_line = ''
                for char in paragraph:
                    test_line = current_line + char
                    bbox = font.getbbox(test_line)
                    text_width = bbox[2] - bbox[0]
                    
                    if text_width <= max_width:
                        current_line = test_line
                    else:
                        if current_line:
                            lines.append(current_line)
                            current_line = char
                        else:
                            # Single character too long, add it anyway
                            lines.append(char)
                            current_line = ''
                
                if current_line:
                    lines.append(current_line)
            else:
                # For English/space-separated text, wrap by word
                words = paragraph.split(' ')
                current_line = ''
                
                for word in words:
                    test_line = current_line + word + ' ' if current_line else word + ' '
                    bbox = font.getbbox(test_line)
                    text_width = bbox[2] - bbox[0]
                    
                    if text_width <= max_width:
                        current_line = test_line
                    else:
                        if current_line:
                            lines.append(current_line.rstrip())
                            current_line = word + ' '
                        else:
                            # Word is too long, add it anyway
                            lines.append(word)
                            current_line = ''
                
                if current_line:
                    lines.append(current_line.rstrip())
        
        return lines
    
    def _draw_text(self, draw, position, text, font, fill_color):
        """
        Draw text using the provided font.
        
        Args:
            draw: PIL ImageDraw object
            position: (x, y) position tuple
            text: Text to draw
            font: Primary font object
            fill_color: Color to fill text with
        """
        try:
            # Convert hex color to RGB if needed
            if isinstance(fill_color, str) and fill_color.startswith('#'):
                fill_color = tuple(int(fill_color[i:i+2], 16) for i in (1, 3, 5))
            
            draw.text(position, text, font=font, fill=fill_color)
        except Exception as e:
            print(f"Warning: Error rendering text: {e}")
            try:
                # Fallback: try with default font
                draw.text(position, text, fill=fill_color)
            except:
                pass
    
    def _draw_form_number(self, draw, form_number, font, fill_color):
        """
        Draw form/row number at bottom left corner
        
        Args:
            draw: PIL ImageDraw object
            form_number: Form/row number to display
            font: Font object to use
            fill_color: Color to fill text with
        """
        try:
            # Create form number text
            form_text = f"#{form_number}"
            
            # Use smaller font for form number (about 1/3 of main font size)
            font_size = max(20, self.font_size // 2)
            form_font = self._get_font_with_size(font_size)
            
            # Get text dimensions
            bbox = form_font.getbbox(form_text)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            
            # Position at bottom left with small margin
            margin = 20
            x = margin
            y = self.height - text_height - margin
            
            # Draw the form number
            draw.text((x, y), form_text, font=form_font, fill=fill_color)
            
        except Exception as e:
            print(f"Warning: Error drawing form number: {e}")
    
    def _draw_form_level(self, draw, form_level, font, fill_color):
        """
        Draw form level (級別) at bottom right corner
        
        Args:
            draw: PIL ImageDraw object
            form_level: Form level/class to display (e.g., "f1", "f2", "f3")
            font: Font object to use
            fill_color: Color to fill text with
        """
        try:
            if not form_level:
                return
            
            # Create form level text
            form_text = str(form_level)
            
            # Use smaller font for form level (about 1/3 of main font size)
            font_size = max(20, self.font_size // 2)
            form_font = self._get_font_with_size(font_size)
            
            # Get text dimensions
            bbox = form_font.getbbox(form_text)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            
            # Position at bottom right with small margin
            margin = 20
            x = self.width - text_width - margin
            y = self.height - text_height - margin
            
            # Draw the form level
            draw.text((x, y), form_text, font=form_font, fill=fill_color)
            
        except Exception as e:
            print(f"Warning: Error drawing form level: {e}")
    
    def generate_image(self, text, output_path, form_number=None, form_level=None):
        """
        Generate an image with the given text
        
        Args:
            text: Text content to add to the image
            output_path: Path where to save the generated image
            form_number: Optional form/row number to display at bottom left
            form_level: Optional form level (級別) to display at bottom right
            
        Returns:
            Path to the generated image
        """
        # Always use the unified rendering approach with Symbola.ttf
        return self._generate_image_pil(text, output_path, form_number=form_number, form_level=form_level)
    
    def _check_imagemagick_available(self):
        """Check if ImageMagick is available"""
        try:
            result = subprocess.run(['which', 'convert'], capture_output=True)
            return result.returncode == 0
        except:
            return False
    
    def _generate_image_imagemagick_label(self, text, output_path):
        """
        Generate image using ImageMagick's label feature for better emoji support
        
        Args:
            text: Text content to add to the image
            output_path: Path where to save the generated image
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Ensure output directory exists
            os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else '.', 
                       exist_ok=True)
            
            # Convert hex colors to ImageMagick format
            bg_color = self.bg_color if self.bg_color.startswith('#') else f"#{self.bg_color}"
            text_color = self.text_color if self.text_color.startswith('#') else f"#{self.text_color}"
            
            # Use ImageMagick convert with label for better emoji support
            cmd = [
                'convert',
                '-size', f'{self.width}x{self.height}',
                f'xc:{bg_color}',
                '-pointsize', str(self.font_size),
                '-fill', text_color,
                '-gravity', 'center',
                f'label:{text}',
                '-composite',
                output_path
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode == 0:
                print(f"✓ Image generated with ImageMagick (emoji support): {output_path}")
                return True
            else:
                print(f"✗ ImageMagick error: {result.stderr}")
                return False
                
        except Exception as e:
            print(f"Error using ImageMagick label: {e}")
            return False
    
    def _generate_image_imagemagick(self, text, output_path):
        """
        Generate image using ImageMagick (convert command) for better emoji support
        
        Args:
            text: Text content to add to the image
            output_path: Path where to save the generated image
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Check if ImageMagick is available
            result = subprocess.run(['which', 'convert'], capture_output=True)
            if result.returncode != 0:
                return False
            
            # Convert hex color to ImageMagick format
            bg_color = self.bg_color if self.bg_color.startswith('#') else f"#{self.bg_color}"
            text_color = self.text_color if self.text_color.startswith('#') else f"#{self.text_color}"
            
            # Create a temporary text file with emoji content
            with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
                f.write(text)
                temp_file = f.name
            
            try:
                # Ensure output directory exists
                os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else '.', 
                           exist_ok=True)
                
                # List available fonts
                fonts_to_try = [
                    'DejaVu-Sans',
                    'Liberation-Sans',
                    'Noto-Sans',
                    'AppleColorEmoji',  # macOS emoji font
                    'NotoColorEmoji',   # Linux emoji font
                    'Segoe-UI-Emoji',   # Windows emoji font
                ]
                
                # Try different fonts to find one that works with emoji
                for font in fonts_to_try:
                    cmd = [
                        'convert',
                        '-size', f'{self.width}x{self.height}',
                        f'xc:{bg_color}',
                        '-gravity', 'center',
                        '-pointsize', str(self.font_size),
                        '-fill', text_color,
                        '-font', font,
                        '-annotate', '+0+0', text,
                        output_path
                    ]
                    
                    result = subprocess.run(cmd, capture_output=True, text=True)
                    if result.returncode == 0:
                        print(f"Image generated successfully with ImageMagick (font: {font}): {output_path}")
                        return True
                
                # If specific fonts don't work, try without specifying font (use default)
                cmd = [
                    'convert',
                    '-size', f'{self.width}x{self.height}',
                    f'xc:{bg_color}',
                    '-gravity', 'center',
                    '-pointsize', str(self.font_size),
                    '-fill', text_color,
                    '-annotate', '+0+0', text,
                    output_path
                ]
                
                result = subprocess.run(cmd, capture_output=True, text=True)
                if result.returncode == 0:
                    print(f"Image generated successfully with ImageMagick (default font): {output_path}")
                    return True
                else:
                    print(f"ImageMagick error: {result.stderr}")
                    return False
                    
            finally:
                # Clean up temporary file
                if os.path.exists(temp_file):
                    os.remove(temp_file)
                
        except Exception as e:
            print(f"Error using ImageMagick: {e}")
            return False
    
    def _generate_image_pil(self, text, output_path, form_number=None, form_level=None):
        """
        Generate image with PIL using the configured font
        
        Args:
            text: Text content to add to the image
            output_path: Path where to save the generated image
            form_number: Optional form/row number to display at bottom left
            form_level: Optional form level (級別) to display at bottom right
            
        Returns:
            Path to the generated image
        """
        # Create image with background color
        image = Image.new('RGB', (self.width, self.height), self.bg_color)
        draw = ImageDraw.Draw(image)
        
        # Calculate optimal font size
        optimal_size = self._calculate_optimal_font_size(text, self.width, self.height)
        print(f"Auto-fitted font size: {optimal_size}px")
        
        # Get the font to use
        if self.smart_font_selection:
            font = self._get_best_font_for_text(text, optimal_size)
        else:
            font = self._get_font_with_size(optimal_size)
        
        # Calculate text area with padding
        padding = 60
        max_text_width = self.width - (2 * padding)
        
        # Wrap text to fit width
        lines = self._wrap_text(text, font, max_text_width)
        
        # Calculate total text height
        line_heights = []
        for line in lines:
            try:
                bbox = font.getbbox(line if line else ' ')
                line_heights.append(bbox[3] - bbox[1])
            except:
                line_heights.append(optimal_size)
        
        line_spacing = 10
        total_text_height = sum(line_heights) + (line_spacing * (len(lines) - 1))
        
        # Calculate starting Y position to center text vertically
        y = (self.height - total_text_height) // 2
        
        # Convert text color if needed
        fill_color = self.text_color
        if isinstance(fill_color, str) and fill_color.startswith('#'):
            fill_color = tuple(int(fill_color[i:i+2], 16) for i in (1, 3, 5))
        
        # Draw each line of text
        for i, line in enumerate(lines):
            if line:
                try:
                    bbox = font.getbbox(line)
                    text_width = bbox[2] - bbox[0]
                except:
                    text_width = len(line) * (optimal_size // 2)
                    
                x = (self.width - text_width) // 2  # Center horizontally
                self._draw_text(draw, (x, y), line, font, fill_color)
            y += line_heights[i] + line_spacing
        
        # Add form number at bottom left if provided
        if form_number:
            self._draw_form_number(draw, form_number, font, fill_color)
        
        # Add form level at bottom right if provided
        if form_level:
            self._draw_form_level(draw, form_level, font, fill_color)
        
        # Ensure output directory exists only if output_path is a string (path)
        if isinstance(output_path, str):
            os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else '.', 
                       exist_ok=True)
        
        # Save image as RGB
        image = image.convert('RGB')
        image.save(output_path, quality=95)
        print(f"✓ Image generated successfully: {output_path}")
        
        return output_path
    
    
    def _get_best_font_for_text(self, text, size):
        """
        Get the best font for the given text.
        Strategy:
        1. Use configured text font if available
        2. Fall back to system/default font
        
        Args:
            text: Text to render
            size: Font size
            
        Returns:
            Font object
        """
        # Use MiSans or custom text font for Chinese/English
        try:
            if self.text_font and os.path.exists(self.text_font):
                return ImageFont.truetype(self.text_font, size)
        except:
            pass
        
        # Fallback to system fonts
        font_paths = [
            "assets/fonts/MiSans-Demibold.ttf",
        ]
        
        for font_path in font_paths:
            if os.path.exists(font_path):
                try:
                    return ImageFont.truetype(font_path, size)
                except:
                    continue
        
        return ImageFont.load_default()
    
    
    def generate_image_with_background(self, text, background_image_path, output_path, form_number=None, form_level=None):
        """
        Generate an image with text overlaid on a background image
        
        Args:
            text: Text content to add to the image
            background_image_path: Path to background image
            output_path: Path where to save the generated image
            form_number: Optional form/row number to display at bottom left
            form_level: Optional form level (級別) to display at bottom right
            
        Returns:
            Path to the generated image
        """
        return self._generate_image_with_background_pil(text, background_image_path, output_path, form_number=form_number, form_level=form_level)
    
    def _generate_image_with_background_pil(self, text, background_image_path, output_path, form_number=None, form_level=None):
        """
        Generate image with background using PIL (fallback when ImageMagick unavailable)
        
        Args:
            text: Text content to add to the image
            background_image_path: Path to background image
            output_path: Path where to save the generated image
            form_number: Optional form/row number to display at bottom left
            form_level: Optional form level (級別) to display at bottom right
            
        Returns:
            Path to the generated image
        """
        # Load and resize background image
        try:
            background = Image.open(background_image_path)
            background = background.resize((self.width, self.height), Image.Resampling.LANCZOS)
            
            # Convert to RGB if necessary
            if background.mode != 'RGB':
                background = background.convert('RGB')
                
        except Exception as e:
            print(f"Error loading background image: {e}")
            print("Falling back to solid color background")
            return self._generate_image_pil(text, output_path, form_number=form_number, form_level=form_level)
        
        # Create semi-transparent overlay for better text readability
        overlay = Image.new('RGBA', (self.width, self.height), (0, 0, 0, 128))
        background_rgba = background.convert('RGBA')
        background_with_overlay = Image.alpha_composite(background_rgba, overlay)
        background = background_with_overlay.convert('RGB')
        
        draw = ImageDraw.Draw(background)
        
        # Calculate optimal font size
        optimal_size = self._calculate_optimal_font_size(text, self.width, self.height)
        print(f"Auto-fitted font size: {optimal_size}px")
        
        # Get the font to use
        if self.smart_font_selection:
            font = self._get_best_font_for_text(text, optimal_size)
        else:
            font = self._get_font_with_size(optimal_size)
        
        # Calculate text area with padding
        padding = 60
        max_text_width = self.width - (2 * padding)
        
        # Wrap text to fit width
        lines = self._wrap_text(text, font, max_text_width)
        
        # Calculate total text height
        line_heights = []
        for line in lines:
            bbox = font.getbbox(line if line else ' ')
            line_heights.append(bbox[3] - bbox[1])
        
        line_spacing = 10
        total_text_height = sum(line_heights) + (line_spacing * (len(lines) - 1))
        
        # Calculate starting Y position to center text vertically
        y = (self.height - total_text_height) // 2
        
        # Use white text for better visibility on dark overlay
        text_color = "#ffffff"
        
        # Draw each line of text
        for i, line in enumerate(lines):
            if line:
                bbox = font.getbbox(line)
                text_width = bbox[2] - bbox[0]
                x = (self.width - text_width) // 2  # Center horizontally
                self._draw_text(draw, (x, y), line, font, text_color)
            y += line_heights[i] + line_spacing
        
        # Add form number at bottom left if provided
        if form_number:
            self._draw_form_number(draw, form_number, font, text_color)
        
        # Add form level at bottom right if provided
        if form_level:
            self._draw_form_level(draw, form_level, font, text_color)
        
        # Ensure output directory exists
        os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else '.', 
                   exist_ok=True)
        
        # Save image
        background.save(output_path, quality=95)
        print(f"Image with background generated successfully: {output_path}")
        
        return output_path
