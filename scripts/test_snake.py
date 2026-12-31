from datetime import date
import unittest
from snake import board, route, render, DAY, Calendar


class ArcadeTests(unittest.TestCase):
    def test_all_week_boundaries(self):
        for start in range(7):
            for period in [1, 2, 13, 43, 364, 1000]:
                days = {date(2026,1,1)+(start+i)*DAY: (i+1 if i%period==0 else 0)
                        for i in range(365)}
                grid = board(days)
                path = route(grid)
                self.assertEqual(len(path),len(set(path)))
                self.assertEqual(sum(grid[cell] for cell in path),sum(days.values()))
                for (x,y),(a,b) in zip(path,path[1:]):
                    self.assertEqual(abs(a-x)+abs(b-y),1)

    def test_extremes(self):
        for value in [0, 1]:
            svg = render({date(2026,1,1)+i*DAY:value for i in range(365)})
            self.assertIn(f'{365*value} CONTRIBUTIONS COLLECTED',svg)
            self.assertIn('prefers-reduced-motion',svg)
            self.assertNotIn('<script',svg)

    def test_missing_data(self):
        with self.assertRaises(ValueError):
            Calendar().days(date(2026,12,31))


if __name__ == '__main__':
    unittest.main()
