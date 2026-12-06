from selftape_coach.text import tokens


def test_tokens_normalise_case_punctuation_and_numbers():
    assert tokens("Don’t—go! 10 o'clock") == ["don't", "go", "ten", "o'clock"]


def test_tokens_split_hyphens_and_two_digit_numbers():
    assert tokens("well-known, 42 times") == ["well", "known", "forty", "two", "times"]


def test_tokens_drop_quote_marks_around_words():
    assert tokens("'Stay,' she said.") == ["stay", "she", "said"]
