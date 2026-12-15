def is_palindrome(s):
    clean = [c.lower() for c in s if c.isalnum()]
    for i in range(len(clean) // 2):
        if clean[i] != clean[-i - 1]:
            return False
    return True
