import pytest
from app.skill_extract import extract_skills


def test_extract_skills_basic():
    """Test basic skill extraction"""
    text = "We are looking for a Python developer with React and AWS experience."
    skills = extract_skills(text)
    
    assert "python" in skills
    assert "react" in skills
    assert "aws" in skills


def test_extract_skills_case_insensitive():
    """Test that skill extraction is case insensitive"""
    text = "PYTHON, JavaScript, and React are required."
    skills = extract_skills(text)
    
    assert "python" in skills
    assert "javascript" in skills
    assert "react" in skills


def test_extract_skills_word_boundaries():
    """Test that skills are matched with word boundaries"""
    # Test that "java" doesn't match when only "javascript" is present
    text = "We use JavaScript for frontend development. Also need Node.js experience."
    skills = extract_skills(text)
    
    # Should match "javascript" but not "java" (when java is only part of javascript)
    assert "javascript" in skills
    assert "java" not in skills  # "java" is not a standalone word here
    assert "node" in skills


def test_extract_skills_separate_words():
    """Test that separate words are matched correctly"""
    # When both "Java" and "JavaScript" appear as separate words, both should match
    text = "We use JavaScript for frontend and Java for backend. Also need Node.js."
    skills = extract_skills(text)
    
    assert "javascript" in skills
    assert "java" in skills  # "Java" appears as a separate word
    assert "node" in skills


def test_extract_skills_empty():
    """Test handling of empty text"""
    assert extract_skills("") == []
    assert extract_skills(None) == []


def test_extract_skills_no_matches():
    """Test when no skills are found"""
    text = "This is a job description with no technical skills mentioned."
    skills = extract_skills(text)
    assert skills == []