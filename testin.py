from recommendations import mod, cosine_similarity


def test_mod():
    # Test a known vector
    result = mod([3, 4])

    # Magnitude of (3,4) = 5
    assert round(result, 3) == 5.000

def test_cosine_similarity():
    # Two identical vectors so similarity = 1
    result1 = cosine_similarity([1, 0], [1, 0])
    assert result1 == 1.0

    # Two perpendicular vectors so similarity = 0
    result2 = cosine_similarity([1, 0], [0, 1])
    assert result2 == 0.0

    # Two similar vectors
    result3 = cosine_similarity([0.8, 0.2], [0.7, 0.3])
    assert round(result3, 3) > 0.9