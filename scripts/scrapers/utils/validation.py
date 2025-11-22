"""
Data validation utilities for scraped content.
Provides quality checks and confidence scoring for extracted data.
"""

import re
import logging
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime

logger = logging.getLogger(__name__)


class DataValidator:
    """Validator for scraped data quality and consistency."""

    # Tennis-specific validation patterns
    TENNIS_SCORE_PATTERN = re.compile(r'^(\d+-\d+\s*)+\(?[\d-]*\)?$')
    PLAYER_NAME_PATTERN = re.compile(r'^[A-Za-z\s\-\.\'À-ÿ]{2,50}$')
    TOURNAMENT_NAME_PATTERN = re.compile(r'^[A-Za-z0-9\s\-\.\'À-ÿ&()]{3,100}$')
    DATE_PATTERN = re.compile(r'^\d{4}-\d{2}-\d{2}$')

    SURFACE_TYPES = {'clay', 'grass', 'hard', 'carpet', 'indoor', 'outdoor'}

    @staticmethod
    def validate_tennis_score(score: str) -> Tuple[bool, str]:
        """
        Validate tennis match score format.

        Args:
            score: Score string to validate

        Returns:
            Tuple of (is_valid, reason)
        """
        if not score or not isinstance(score, str):
            return False, "Score must be a non-empty string"

        score = score.strip()
        if not score:
            return False, "Score cannot be empty"

        # Check basic pattern
        if not DataValidator.TENNIS_SCORE_PATTERN.match(score):
            return False, f"Score format invalid: {score}"

        # Check for reasonable set scores (0-7 is typical)
        sets = score.split()
        for set_score in sets:
            if '(' in set_score:  # Handle tiebreaks like (7-6)
                continue
            parts = set_score.split('-')
            if len(parts) != 2:
                return False, f"Invalid set format: {set_score}"

            try:
                score1, score2 = int(parts[0]), int(parts[1])
                if not (0 <= score1 <= 7 and 0 <= score2 <= 7):
                    return False, f"Unrealistic set score: {set_score}"
                # Ensure there's a winner (at least 6 games and 2+ difference, or 7-5/6)
                if max(score1, score2) < 6:
                    return False, f"Incomplete set: {set_score}"
                if abs(score1 - score2) < 2 and max(score1, score2) < 7:
                    return False, f"Invalid set difference: {set_score}"
            except ValueError:
                return False, f"Non-numeric score: {set_score}"

        return True, "Valid tennis score"

    @staticmethod
    def validate_player_name(name: str) -> Tuple[bool, str]:
        """
        Validate tennis player name.

        Args:
            name: Player name to validate

        Returns:
            Tuple of (is_valid, reason)
        """
        if not name or not isinstance(name, str):
            return False, "Player name must be a non-empty string"

        name = name.strip()
        if len(name) < 2:
            return False, "Player name too short"
        if len(name) > 50:
            return False, "Player name too long"

        if not DataValidator.PLAYER_NAME_PATTERN.match(name):
            return False, f"Invalid characters in player name: {name}"

        # Check for common titles that shouldn't be in names
        invalid_prefixes = ['mr', 'mrs', 'ms', 'dr', 'prof']
        if any(name.lower().startswith(prefix + ' ') for prefix in invalid_prefixes):
            return False, f"Invalid prefix in player name: {name}"

        return True, "Valid player name"

    @staticmethod
    def validate_tournament_name(name: str) -> Tuple[bool, str]:
        """
        Validate tournament name.

        Args:
            name: Tournament name to validate

        Returns:
            Tuple of (is_valid, reason)
        """
        if not name or not isinstance(name, str):
            return False, "Tournament name must be a non-empty string"

        name = name.strip()
        if len(name) < 3:
            return False, "Tournament name too short"
        if len(name) > 100:
            return False, "Tournament name too long"

        if not DataValidator.TOURNAMENT_NAME_PATTERN.match(name):
            return False, f"Invalid characters in tournament name: {name}"

        return True, "Valid tournament name"

    @staticmethod
    def validate_date(date_str: str) -> Tuple[bool, str]:
        """
        Validate date string format.

        Args:
            date_str: Date string to validate

        Returns:
            Tuple of (is_valid, reason)
        """
        if not date_str or not isinstance(date_str, str):
            return False, "Date must be a non-empty string"

        if not DataValidator.DATE_PATTERN.match(date_str):
            return False, f"Invalid date format (expected YYYY-MM-DD): {date_str}"

        try:
            datetime.fromisoformat(date_str)
            return True, "Valid date"
        except ValueError:
            return False, f"Invalid date value: {date_str}"

    @staticmethod
    def validate_surface(surface: str) -> Tuple[bool, str]:
        """
        Validate court surface type.

        Args:
            surface: Surface type to validate

        Returns:
            Tuple of (is_valid, reason)
        """
        if not surface or not isinstance(surface, str):
            return False, "Surface must be a non-empty string"

        surface = surface.lower().strip()
        if surface not in DataValidator.SURFACE_TYPES:
            return False, f"Unknown surface type: {surface}"

        return True, "Valid surface type"

    @staticmethod
    def calculate_confidence_score(data: Dict[str, Any]) -> float:
        """
        Calculate confidence score for extracted data.

        Args:
            data: Dictionary of extracted data

        Returns:
            Confidence score between 0 and 1
        """
        total_checks = 0
        passed_checks = 0

        # Validate each field if present
        field_validators = {
            'player1': DataValidator.validate_player_name,
            'player2': DataValidator.validate_player_name,
            'score': DataValidator.validate_tennis_score,
            'tournament': DataValidator.validate_tournament_name,
            'date': DataValidator.validate_date,
            'surface': DataValidator.validate_surface,
        }

        for field, validator in field_validators.items():
            if field in data and data[field] is not None:
                total_checks += 1
                is_valid, _ = validator(str(data[field]))
                if is_valid:
                    passed_checks += 1

        # Additional checks
        if 'score' in data and data['score']:
            total_checks += 1
            # Check if score contains numbers
            if re.search(r'\d', str(data['score'])):
                passed_checks += 1

        if 'tournament' in data and data['tournament']:
            total_checks += 1
            # Check for common tournament keywords
            tournament_keywords = ['open', 'championships', 'cup', 'masters', 'tournament']
            if any(keyword in str(data['tournament']).lower() for keyword in tournament_keywords):
                passed_checks += 1

        # Calculate score
        if total_checks == 0:
            return 0.0

        base_score = passed_checks / total_checks

        # Bonus for having all required fields
        required_fields = {'player1', 'player2', 'score', 'tournament', 'date'}
        if all(field in data and data[field] for field in required_fields):
            base_score = min(1.0, base_score + 0.2)

        return round(base_score, 2)

    @staticmethod
    def validate_match_data(data: Dict[str, Any]) -> Tuple[bool, str, float]:
        """
        Comprehensive validation of match data.

        Args:
            data: Match data dictionary

        Returns:
            Tuple of (is_valid, reason, confidence_score)
        """
        issues = []
        confidence = DataValidator.calculate_confidence_score(data)

        # Required fields check
        required_fields = ['player1', 'player2', 'score', 'tournament', 'date']
        for field in required_fields:
            if field not in data or not data[field]:
                issues.append(f"Missing required field: {field}")

        # Field validation
        if 'player1' in data and data['player1']:
            is_valid, reason = DataValidator.validate_player_name(str(data['player1']))
            if not is_valid:
                issues.append(f"player1: {reason}")

        if 'player2' in data and data['player2']:
            is_valid, reason = DataValidator.validate_player_name(str(data['player2']))
            if not is_valid:
                issues.append(f"player2: {reason}")

        if 'score' in data and data['score']:
            is_valid, reason = DataValidator.validate_tennis_score(str(data['score']))
            if not is_valid:
                issues.append(f"score: {reason}")

        if 'tournament' in data and data['tournament']:
            is_valid, reason = DataValidator.validate_tournament_name(str(data['tournament']))
            if not is_valid:
                issues.append(f"tournament: {reason}")

        if 'date' in data and data['date']:
            is_valid, reason = DataValidator.validate_date(str(data['date']))
            if not is_valid:
                issues.append(f"date: {reason}")

        if 'surface' in data and data['surface']:
            is_valid, reason = DataValidator.validate_surface(str(data['surface']))
            if not is_valid:
                issues.append(f"surface: {reason}")

        # Overall validation
        is_valid = len(issues) == 0
        reason = "Valid" if is_valid else "; ".join(issues)

        return is_valid, reason, confidence

    @staticmethod
    def sanitize_text(text: str) -> str:
        """
        Sanitize extracted text by removing extra whitespace and normalizing.

        Args:
            text: Text to sanitize

        Returns:
            Sanitized text
        """
        if not text:
            return ""

        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text.strip())

        # Remove common artifacts
        text = re.sub(r'[^\w\s\-\.\'À-ÿ&()]+', '', text)

        return text.strip()

    @staticmethod
    def extract_numbers(text: str) -> List[int]:
        """
        Extract all numbers from text.

        Args:
            text: Text to extract numbers from

        Returns:
            List of integers found in text
        """
        numbers = re.findall(r'\d+', text)
        return [int(n) for n in numbers]