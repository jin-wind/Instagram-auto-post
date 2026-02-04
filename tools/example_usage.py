#!/usr/bin/env python3
"""
Example usage of the image generator
Demonstrates how to create images with text content
"""

import os


import sys

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT_DIR)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from image_generator import ImageGenerator


def example_basic_image():
    """Generate a basic image with text on solid background"""
    print("Example 1: Basic image with solid background")
    
    generator = ImageGenerator(
        width=1080,
        height=1080,
        bg_color="#4A90E2",  # Nice blue color
        text_color="#FFFFFF",  # White text
        font_size=52
    )
    
    text = """Welcome to Instagram Auto Post!

This is an example of automatically generated content from Google Forms.

The text is wrapped and centered beautifully."""
    
    output_path = "generated_images/example_basic.jpg"
    generator.generate_image(text, output_path)
    print(f"Generated: {output_path}\n")


def example_with_background():
    """Generate image with text on background image"""
    print("Example 2: Image with custom background (if available)")
    
    generator = ImageGenerator(
        width=1080,
        height=1080,
        font_size=60
    )
    
    text = """Beautiful Quote

"The best time to plant a tree was 20 years ago. 
The second best time is now."

- Chinese Proverb"""
    
    # You would need an actual background image for this
    background_path = "backgrounds/sample.jpg"
    output_path = "generated_images/example_with_bg.jpg"
    
    if os.path.exists(background_path):
        generator.generate_image_with_background(text, background_path, output_path)
        print(f"Generated: {output_path}\n")
    else:
        print(f"Background image not found at {background_path}")
        print("Generating with solid background instead...")
        generator.generate_image(text, output_path)
        print(f"Generated: {output_path}\n")


def example_different_styles():
    """Generate images with different style configurations"""
    print("Example 3: Multiple style variations")
    
    text = "Simple but effective message for Instagram"
    
    styles = [
        {
            'name': 'dark_theme',
            'bg_color': '#1a1a1a',
            'text_color': '#ffffff',
            'font_size': 48
        },
        {
            'name': 'pastel_pink',
            'bg_color': '#FFB6C1',
            'text_color': '#8B4789',
            'font_size': 54
        },
        {
            'name': 'professional',
            'bg_color': '#2C3E50',
            'text_color': '#ECF0F1',
            'font_size': 46
        },
    ]
    
    for style in styles:
        generator = ImageGenerator(
            width=1080,
            height=1080,
            bg_color=style['bg_color'],
            text_color=style['text_color'],
            font_size=style['font_size']
        )
        
        output_path = f"generated_images/example_{style['name']}.jpg"
        generator.generate_image(text, output_path)
        print(f"Generated {style['name']}: {output_path}")
    
    print()


def main():
    """Run all examples"""
    print("=" * 60)
    print("Image Generator Examples")
    print("=" * 60)
    print()
    
    # Create output directory
    os.makedirs("generated_images", exist_ok=True)
    
    # Run examples
    example_basic_image()
    example_with_background()
    example_different_styles()
    
    print("=" * 60)
    print("Examples complete! Check the 'generated_images' folder.")
    print("=" * 60)


if __name__ == "__main__":
    main()
