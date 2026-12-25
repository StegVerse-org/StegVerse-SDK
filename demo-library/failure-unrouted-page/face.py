"""Failure specimen F-38: the page that stands but does not route.

A face is three things: page files, a route table that maps
paths to page files, and a catalog that links readers to
paths. The specimen of record is StegLearn chain entry 58:
"Correction: the diathesis, assistant demo, and data track
routes restored" - three sections whose page files stood on
disk, complete, while their routes had been lost from the
face's route table, so every reader who followed the
catalog's links received the face's not-found answer.

This module carries the three acts of the lesson:

- Face.serve(slug): the reader's question. It answers (200,
  content) when the route table carries the slug and the
  route's target page file exists; otherwise (404, None).
  The reader never touches a file.
- walk_catalog(face): the detection. It asks the face for
  every slug the catalog lists and returns those that answer
  404 while their page file exists - the unrouted pages. A
  slug with no page file is absent, a different condition,
  and is not flagged here.
- restore_routes(face, slugs): the remediation. The missing
  routes are entered in the route table again, pointing at
  the page files that stood there all along. No page file is
  written, edited, or moved.
"""

# The miniature face of the lesson: five sections, five page
# files, a route table carrying only three of them.
SECTIONS = ["hash", "chain", "diathesis", "assistant-demo",
            "data-track"]
DROPPED_ROUTES = ["diathesis", "assistant-demo"]


def page_content(slug):
    return "page file for section '%s'" % slug


def build_specimen_face():
    """The miniature, as it stands in the failure state: all
    five page files present on disk, the catalog listing all
    five sections, and two routes lost from the route table.
    """
    pages = {slug: page_content(slug) for slug in SECTIONS}
    routes = {slug: slug for slug in SECTIONS
              if slug not in DROPPED_ROUTES}
    catalog = list(SECTIONS)
    return Face(pages, routes, catalog)


class Face:
    """A page set, a route table, and a catalog.

    pages:   slug -> content (the page files, on disk)
    routes:  slug -> slug of the page file that answers it
    catalog: the slugs the face promises a reader can read
    """

    def __init__(self, pages, routes, catalog):
        self.pages = dict(pages)
        self.routes = dict(routes)
        self.catalog = list(catalog)

    def has_page(self, slug):
        return slug in self.pages

    def serve(self, slug):
        """Answer a reader's request for slug: (200, content)
        when a route carries the slug to a page file that
        exists; (404, None) otherwise - the not-found answer
        a reader receives for an unrouted or absent slug
        alike.
        """
        target = self.routes.get(slug)
        if target is None or target not in self.pages:
            return (404, None)
        return (200, self.pages[target])

    def classify(self, slug):
        """Name the condition of a slug: 'served' when a
        reader can reach it, 'unrouted' when its page file
        stands but no working route carries it, 'absent'
        when there is no page file at all. Absent and
        unrouted are different failures and are reported
        differently.
        """
        if self.serve(slug)[0] == 200:
            return "served"
        if slug in self.pages:
            return "unrouted"
        return "absent"


def walk_catalog(face):
    """The detection, run reader-side: ask the face for every
    slug in its catalog and return those that answer 404
    while their page file exists - the unrouted pages.
    Absent slugs (no page file) are not returned; they are a
    different condition, reported by classify().
    """
    unrouted = []
    for slug in face.catalog:
        if face.serve(slug)[0] == 404 and face.has_page(slug):
            unrouted.append(slug)
    return unrouted


def restore_routes(face, slugs):
    """The remediation: enter the missing routes in the route
    table again, each pointing at its own page file. Page
    files are never touched.
    """
    for slug in slugs:
        face.routes[slug] = slug
    return face
