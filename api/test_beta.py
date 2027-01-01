"""Ten independent clients, real commits, disposable PostgreSQL schema."""

from concurrent.futures import ThreadPoolExecutor
from statistics import median, quantiles
from time import perf_counter
from unittest import TestCase, skipUnless
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from api import beta, test_portal as portal
from api.schema import Portal, Plan, AIAllowance


@skipUnless(portal.URL, "Requires disposable V1_TEST_POSTGRES")
class BetaChecks(TestCase):
    def setUp(self):
        schema = "cohort_" + uuid4().hex
        engine = create_engine(
            portal.URL,
            connect_args={"options": "-csearch_path=" + schema},
            pool_size=12,
        )
        self.addCleanup(engine.dispose)
        with engine.begin() as conn:
            conn.exec_driver_sql("CREATE SCHEMA " + schema)
            Portal.metadata.create_all(conn)

        def cleanup():
            with engine.begin() as conn:
                conn.exec_driver_sql("DROP SCHEMA " + schema + " CASCADE")

        self.addCleanup(cleanup)
        self.factory = sessionmaker(engine)

        def session():
            with self.factory() as db:
                yield db

        self.enterContext(
            patch.dict(portal.app.dependency_overrides, {portal.db_session: session})
        )
        self.enterContext(
            patch.dict(
                "os.environ",
                PORTAL_BETA_CAP="10",
                PORTAL_ADMIN_IDS="",
                PORTAL_MAIL="off",
            )
        )

    def test_catalogue(self):
        with self.factory.begin() as db:
            self.assertEqual(len(list(beta.catalogue(db))), 3)
            self.assertIsNone(db.get(Plan, "STARTER"))
            list(beta.catalogue(db, True))
            db.get(Plan, "STARTER").amount = 12345
            db.get(Plan, "BUSINESS").active = False
            db.add(AIAllowance(tier="plan:STARTER", allowance=17))
            db.flush()
            list(beta.catalogue(db, True))
        with TestClient(portal.app) as c:
            data = c.get("/api/pricing").json()
            self.assertEqual(
                [(p["amount"], p["quota"]) for p in data["plans"]],
                [(12345, 30), (49900, 100)],
            )
            self.assertEqual(data["ai_limits"]["STARTER"], 17)

    def test_cohort(self):
        clients = [
            self.enterContext(
                TestClient(portal.app, headers=portal.HEADERS, base_url=portal.ORIGIN)
            )
            for _ in range(11)
        ]

        def signup(c):
            auth = dict(
                email=uuid4().hex + "@example.com", password="beta-test-only-123"
            )
            status = c.post(
                "/api/register", json=dict(auth, business="Beta studio")
            ).status_code
            return c, auth, status

        def upload(c):
            case = portal.PortalChecks()
            case.user = c
            response = case.submit()
            self.assertEqual(response.status_code, 200, response.text)
            self.assertEqual(response.json()["total"][2], 2650000)
            return response.json()["id"]

        with ThreadPoolExecutor(11) as pool:
            results = list(pool.map(signup, clients))
            self.assertCountEqual([r[2] for r in results], [201] * 10 + [403])
            users = [c for c, _, status in results if status == 201]
            ids = list(pool.map(upload, users))
            self.assertEqual(len(set(ids)), 10)

            def read(i):
                c = users[i]
                timings = []
                for _ in range(5):
                    for path in ["/api/me", "/api/reports", "/api/reports/" + ids[i]]:
                        start = perf_counter()
                        r = c.get(path)
                        timings.append((perf_counter() - start) * 1000)
                        self.assertEqual(r.status_code, 200)
                        if path == "/api/reports":
                            self.assertEqual(
                                [item["id"] for item in r.json()], [ids[i]]
                            )
                return timings

            start = perf_counter()
            times = sum(pool.map(read, range(10)), [])
            elapsed = perf_counter() - start
            print(
                f"Beta reads {len(times)} p50 {median(times):.1f}ms p95 {quantiles(times,n=100)[94]:.1f}ms {len(times)/elapsed:.1f} req/s"
            )
            for i, c in enumerate(users):
                self.assertEqual(c.get("/api/reports/" + ids[i - 1]).status_code, 404)
            c, auth, _ = next(r for r in results if r[2] == 201)
            c.cookies.clear()
            self.assertEqual(c.post("/api/login", json=auth).status_code, 200)
