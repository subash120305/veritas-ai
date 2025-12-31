#!/usr/bin/env python3
"""
Setup script for Meta-Cognitive Neuro-Symbolic Agent.

Install with:
    pip install -e .
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

with open("requirements.txt", "r", encoding="utf-8") as fh:
    requirements = [line.strip() for line in fh if line.strip() and not line.startswith("#")]

setup(
    name="meta-cognitive-nesy-agent",
    version="1.0.0",
    author="Research Project",
    author_email="research@example.com",
    description="A Meta-Cognitive Neuro-Symbolic Agent with Self-Correction",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/research/meta-cognitive-nesy-agent",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Science/Research",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
    ],
    python_requires=">=3.10",
    install_requires=requirements,
    extras_require={
        "dev": [
            "pytest>=7.4.0",
            "pytest-cov>=4.1.0",
            "black>=23.0.0",
            "flake8>=6.0.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "nesy-agent=main:main",
        ],
    },
)
