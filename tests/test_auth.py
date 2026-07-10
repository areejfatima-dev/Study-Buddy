import unittest

from routers.auth import hash_password, verify_password


class AuthPasswordTests(unittest.TestCase):
    def test_password_hashing_and_verification(self):
        password = "secret123"
        hashed = hash_password(password)

        self.assertNotEqual(hashed, password)
        self.assertTrue(verify_password(password, hashed))
        self.assertFalse(verify_password("wrong-password", hashed))


if __name__ == "__main__":
    unittest.main()
