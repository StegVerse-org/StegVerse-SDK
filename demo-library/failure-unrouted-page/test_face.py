"""Tests for failure specimen F-38 (the page that stands but
does not route). Each test is one claim of the lesson, run as
an experiment: the specimen face carries the failure (two
routes lost, all five page files standing), the reader-side
walk flags exactly the unrouted sections, and the
remediation - restoring the routes, touching no page file -
makes every catalog section serve again. Absence (no page
file at all) is a different condition and is reported
differently.
"""
import unittest

from face import (DROPPED_ROUTES, SECTIONS, Face,
                  build_specimen_face, restore_routes,
                  walk_catalog)


class SpecimenFaceTest(unittest.TestCase):
    def setUp(self):
        self.face = build_specimen_face()

    def test_catalog_lists_all_five_sections(self):
        # The catalog is the promise: it still names the two
        # sections whose routes are gone.
        self.assertEqual(self.face.catalog, SECTIONS)

    def test_all_five_page_files_stand(self):
        for slug in SECTIONS:
            self.assertTrue(self.face.has_page(slug))

    def test_routed_sections_serve_their_pages(self):
        for slug in ("hash", "chain", "data-track"):
            status, content = self.face.serve(slug)
            self.assertEqual(status, 200)
            self.assertIn(slug, content)

    def test_dropped_sections_answer_not_found(self):
        for slug in DROPPED_ROUTES:
            self.assertEqual(self.face.serve(slug), (404, None))

    def test_walk_flags_exactly_the_two_dropped_routes(self):
        self.assertEqual(sorted(walk_catalog(self.face)),
                         sorted(DROPPED_ROUTES))

    def test_flagged_slugs_have_page_files(self):
        # The failure is routing, not content: every flagged
        # slug's page file exists and is complete.
        for slug in walk_catalog(self.face):
            self.assertTrue(self.face.has_page(slug))
            self.assertEqual(self.face.classify(slug), "unrouted")


class RemediationTest(unittest.TestCase):
    def test_restoration_serves_every_catalog_section(self):
        face = build_specimen_face()
        restore_routes(face, walk_catalog(face))
        self.assertEqual(walk_catalog(face), [])
        for slug in face.catalog:
            status, _ = face.serve(slug)
            self.assertEqual(status, 200)

    def test_restoration_touches_no_page_file(self):
        face = build_specimen_face()
        before = dict(face.pages)
        restore_routes(face, DROPPED_ROUTES)
        self.assertEqual(face.pages, before)


class AbsenceTest(unittest.TestCase):
    def test_never_written_slug_is_absent_not_unrouted(self):
        face = build_specimen_face()
        face.catalog.append("never-written")
        # The walk does not flag it: there is no page file
        # standing orphaned behind a missing route.
        self.assertNotIn("never-written", walk_catalog(face))
        self.assertEqual(face.classify("never-written"), "absent")
        self.assertEqual(face.serve("never-written"), (404, None))

    def test_dangling_route_is_absent_not_unrouted(self):
        # A route whose target page file does not exist: the
        # reader still gets not-found, but no page stands to
        # be orphaned, so the condition reported is absence.
        face = Face(pages={}, routes={"ghost": "ghost"},
                    catalog=["ghost"])
        self.assertEqual(face.serve("ghost"), (404, None))
        self.assertEqual(face.classify("ghost"), "absent")
        self.assertEqual(walk_catalog(face), [])

    def test_healthy_face_walks_clean(self):
        face = build_specimen_face()
        restore_routes(face, DROPPED_ROUTES)
        self.assertEqual(walk_catalog(face), [])
        for slug in SECTIONS:
            self.assertEqual(face.classify(slug), "served")


if __name__ == "__main__":
    unittest.main(verbosity=2)
