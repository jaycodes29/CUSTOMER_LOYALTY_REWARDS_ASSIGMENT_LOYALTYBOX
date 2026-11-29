import os, tempfile, unittest, sqlite3, hashlib
from werkzeug.security import generate_password_hash, check_password_hash

def code_hash(code):
    return hashlib.sha256(code.strip().upper().encode()).hexdigest()

class CoreLogicTests(unittest.TestCase):
    def test_password_is_hashed(self):
        stored = generate_password_hash("example-password")
        self.assertNotEqual(stored, "example-password")
        self.assertTrue(check_password_hash(stored, "example-password"))

    def test_purchase_code_hash_is_normalized(self):
        self.assertEqual(code_hash(" abcd1234 "), code_hash("ABCD1234"))

    def test_purchase_code_hash_is_not_plain_text(self):
        code = "ABCD1234"
        self.assertNotEqual(code_hash(code), code)

    def test_code_unique_and_one_use_data_rule(self):
        fd, path = tempfile.mkstemp()
        os.close(fd)
        try:
            con = sqlite3.connect(path)
            con.execute("CREATE TABLE codes(code_hash TEXT UNIQUE, used_by INTEGER)")
            con.execute("INSERT INTO codes VALUES(?, NULL)", (code_hash("ONECODE"),))
            with self.assertRaises(sqlite3.IntegrityError):
                con.execute("INSERT INTO codes VALUES(?, NULL)", (code_hash("ONECODE"),))
            con.execute("UPDATE codes SET used_by=7 WHERE code_hash=? AND used_by IS NULL",
                        (code_hash("ONECODE"),))
            con.commit()
            self.assertEqual(con.execute("SELECT used_by FROM codes").fetchone()[0], 7)
            con.close()
        finally:
            os.remove(path)

if __name__ == "__main__":
    unittest.main()
