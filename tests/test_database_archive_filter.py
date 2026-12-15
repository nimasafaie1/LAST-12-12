import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import database


class ExamArchiveFilterTests(unittest.TestCase):
    def test_archive_rows_are_excluded_from_ordinary_exam_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            test_db = str(Path(tmp) / 'archive-test.db')
            with patch.object(database, 'DB_NAME', test_db):
                database.create_tables()
                conn = database.connect()
                conn.executemany(
                    """INSERT INTO exams
                       (provider, subject, grade, exam_date, is_archive)
                       VALUES (?, ?, ?, ?, ?)""",
                    [
                        ('نهایی', 'شیمی', 'دوازدهم', '۱۸ خرداد ۱۴۰۴', 0),
                        ('نهایی', 'شیمی', 'دوازدهم', '۱۸ خرداد ۱۴۰۴', 1),
                    ],
                )
                conn.commit()
                conn.close()

                rows = database.get_unique_exam_dates('نهایی', 'شیمی', 'دوازدهم')
                self.assertEqual(len(rows), 1)
                self.assertEqual(rows[0]['duplicate_ids'], [])


if __name__ == '__main__':
    unittest.main()
