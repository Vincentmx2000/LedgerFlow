"""Comprehensive API & security test suite for LedgerFlow Django REST Framework backend."""
from decimal import Decimal
import json

from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.people.models import Person
from apps.vaults.models import VaultContribution


class LedgerFlowAPITestSuite(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user_a_data = {
            "name": "Alice Founder",
            "email": "alice@example.com",
            "password": "securepassword123",
            "currency": "USD",
        }
        self.user_b_data = {
            "name": "Bob Manager",
            "email": "bob@example.com",
            "password": "bobpassword123",
            "currency": "INR",
        }

    def _register_and_auth(self, user_data):
        res = self.client.post("/api/auth/register", user_data, format="json")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED, res.data)
        self.assertTrue(res.data["success"])
        self.assertIn("token", res.data)
        self.assertIn("access", res.data)
        self.assertIn("refresh", res.data)
        self.assertIn("_id", res.data["user"])
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")
        return client, res.data

    def test_health_endpoints(self):
        for path in ("/api/health", "/api/health/", "/health", "/"):
            res = self.client.get(path)
            self.assertEqual(res.status_code, status.HTTP_200_OK)
            self.assertEqual(res.data["status"], "ok")
            self.assertEqual(res.data["database"], "connected")
            self.assertEqual(res.data["backend"], "django")

    def test_auth_flow_register_login_refresh_logout_and_profile(self):
        client_a, reg = self._register_and_auth(self.user_a_data)

        # Duplicate email rejected
        dup = self.client.post("/api/auth/register", self.user_a_data, format="json")
        self.assertEqual(dup.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(dup.data["success"])

        # Login with wrong password fails
        bad_login = self.client.post(
            "/api/auth/login",
            {"email": "alice@example.com", "password": "wrongpassword"},
            format="json",
        )
        self.assertEqual(bad_login.status_code, status.HTTP_401_UNAUTHORIZED)

        # Login succeeds
        login_res = self.client.post(
            "/api/auth/login",
            {"email": "ALICE@example.com", "password": "securepassword123"},
            format="json",
        )
        self.assertEqual(login_res.status_code, status.HTTP_200_OK)
        refresh_token = login_res.data["refresh"]

        # GET /api/auth/me
        me = client_a.get("/api/auth/me")
        self.assertEqual(me.status_code, status.HTTP_200_OK)
        self.assertEqual(me.data["user"]["email"], "alice@example.com")
        self.assertEqual(me.data["user"]["currency"], "USD")

        # PUT /api/auth/profile
        prof = client_a.put("/api/auth/profile", {"name": "Alice Updated", "currency": "eur"}, format="json")
        self.assertEqual(prof.status_code, status.HTTP_200_OK)
        self.assertEqual(prof.data["user"]["name"], "Alice Updated")
        self.assertEqual(prof.data["user"]["currency"], "EUR")

        # Refresh token rotation
        ref_res = self.client.post("/api/auth/refresh", {"refresh": refresh_token}, format="json")
        self.assertEqual(ref_res.status_code, status.HTTP_200_OK)
        new_refresh = ref_res.data["refresh"]
        self.assertNotEqual(new_refresh, refresh_token)

        # Old rotated refresh token cannot be reused
        reuse = self.client.post("/api/auth/refresh", {"refresh": refresh_token}, format="json")
        self.assertEqual(reuse.status_code, status.HTTP_401_UNAUTHORIZED)

        # Logout blacklists new refresh token
        logout_res = client_a.post("/api/auth/logout", {"refresh": new_refresh}, format="json")
        self.assertEqual(logout_res.status_code, status.HTTP_200_OK)
        after_logout = self.client.post("/api/auth/refresh", {"refresh": new_refresh}, format="json")
        self.assertEqual(after_logout.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_unauthorized_access_blocked(self):
        protected = [
            "/api/auth/me",
            "/api/people",
            "/api/roles",
            "/api/transactions",
            "/api/vaults",
            "/api/split-collections",
            "/api/plans",
            "/api/dashboard",
        ]
        for path in protected:
            res = self.client.get(path)
            self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED, path)
            self.assertFalse(res.data["success"])

    def test_people_and_custom_roles_crud_and_isolation(self):
        client_a, _ = self._register_and_auth(self.user_a_data)
        client_b, _ = self._register_and_auth(self.user_b_data)

        # Default roles returned
        roles_res = client_a.get("/api/roles")
        self.assertEqual(roles_res.status_code, status.HTTP_200_OK)
        self.assertEqual(roles_res.data["defaultRoles"], ["Customer", "Supplier", "Staff", "Vendor", "Consultant"])

        # Reject duplicate of default role (case-insensitive)
        dup_def = client_a.post("/api/roles", {"name": "customer"}, format="json")
        self.assertEqual(dup_def.status_code, status.HTTP_400_BAD_REQUEST)

        # Create custom role
        cr = client_a.post("/api/roles", {"name": "Partner"}, format="json")
        self.assertEqual(cr.status_code, status.HTTP_201_CREATED)
        role_id = cr.data["data"]["_id"]

        # Reject case-insensitive duplicate custom role
        dup_custom = client_a.post("/api/roles", {"name": "PARTNER"}, format="json")
        self.assertEqual(dup_custom.status_code, status.HTTP_400_BAD_REQUEST)

        # Invalid phone rejected
        bad_person = client_a.post("/api/people", {"name": "Invalid Phone", "phone": "12345"}, format="json")
        self.assertEqual(bad_person.status_code, status.HTTP_400_BAD_REQUEST)

        # Create person with custom role
        p_res = client_a.post(
            "/api/people",
            {
                "name": "Acme Logistics",
                "role": "Partner",
                "companyName": "Acme Corp",
                "phone": "987-654-3210",
                "email": "acme@example.com",
                "group": "Clients",
                "address": "100 Main St",
            },
            format="json",
        )
        self.assertEqual(p_res.status_code, status.HTTP_201_CREATED, p_res.data)
        person = p_res.data["data"]
        self.assertEqual(person["phone"], "9876543210")
        self.assertEqual(person["mobile"], "9876543210")
        self.assertEqual(person["type"], "Partner")
        person_id = person["_id"]

        # Rename custom role cascades onto Person
        ren = client_a.put(f"/api/roles/{role_id}", {"name": "Strategic Partner"}, format="json")
        self.assertEqual(ren.status_code, status.HTTP_200_OK)
        self.assertEqual(Person.objects.get(id=person_id).role, "Strategic Partner")

        # Search and filter
        filt = client_a.get("/api/people?role=Strategic+Partner&group=Clients&search=Acme")
        self.assertEqual(filt.data["count"], 1)

        # Isolation: Bob cannot view, edit, or delete Alice's person or role
        self.assertEqual(client_b.get("/api/people").data["count"], 0)
        self.assertEqual(client_b.get(f"/api/people/{person_id}").status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(client_b.put(f"/api/people/{person_id}", {"name": "Hack"}, format="json").status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(client_b.delete(f"/api/people/{person_id}").status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(client_b.delete(f"/api/roles/{role_id}").status_code, status.HTTP_404_NOT_FOUND)

        # Delete custom role and person
        self.assertEqual(client_a.delete(f"/api/roles/{role_id}").status_code, status.HTTP_200_OK)
        self.assertEqual(client_a.delete(f"/api/people/{person_id}").status_code, status.HTTP_200_OK)

    def test_transactions_vaults_splits_planner_and_dashboard(self):
        client_a, _ = self._register_and_auth(self.user_a_data)
        client_b, _ = self._register_and_auth(self.user_b_data)

        p1 = client_a.post(
            "/api/people",
            {"name": "Client One", "phone": "1112223334", "role": "Customer"},
            format="json",
        ).data["data"]["_id"]
        p2 = client_a.post(
            "/api/people",
            {"name": "Client Two", "phone": "2223334445", "role": "Vendor"},
            format="json",
        ).data["data"]["_id"]
        p3 = client_a.post(
            "/api/people",
            {"name": "Client Three", "phone": "3334445556", "role": "Staff"},
            format="json",
        ).data["data"]["_id"]

        # Bob cannot link Alice's person to a transaction (IDOR protection)
        idor_tx = client_b.post(
            "/api/transactions",
            {"type": "Sale", "amount": 50, "party": p1},
            format="json",
        )
        self.assertEqual(idor_tx.status_code, status.HTTP_400_BAD_REQUEST)

        # Negative/zero amount rejected
        self.assertEqual(
            client_a.post("/api/transactions", {"type": "Sale", "amount": -10}, format="json").status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        # Create transactions with decimal precision (0.1 + 0.2 case)
        t1 = client_a.post(
            "/api/transactions",
            {"type": "Sale", "amount": 100.10, "party": p1, "date": "2026-10-01", "notes": "Invoice A"},
            format="json",
        )
        t2 = client_a.post(
            "/api/transactions",
            {"type": "Receipt", "amount": 50.20, "party": p1, "date": "2026-10-05", "notes": "Receipt A"},
            format="json",
        )
        t3 = client_a.post(
            "/api/transactions",
            {"type": "Expense", "amount": 30.30, "date": "2026-10-10", "notes": "Hosting"},
            format="json",
        )
        self.assertEqual(t1.status_code, status.HTTP_201_CREATED)
        self.assertEqual(t1.data["data"]["party"]["_id"], p1)
        self.assertEqual(t2.status_code, status.HTTP_201_CREATED)
        self.assertEqual(t3.status_code, status.HTTP_201_CREATED)

        # Date range & uncategorized filtering
        tx_range = client_a.get("/api/transactions?startDate=2026-10-02&endDate=2026-10-09")
        self.assertEqual(tx_range.data["count"], 1)
        tx_uncat = client_a.get("/api/transactions?uncategorized=true")
        self.assertEqual(tx_uncat.data["count"], 1)

        # Vault lifecycle + contribution ledger
        v_res = client_a.post(
            "/api/vaults",
            {"name": "Emergency Fund", "targetAmount": 1000, "currentAllocated": 200},
            format="json",
        )
        self.assertEqual(v_res.status_code, status.HTTP_201_CREATED)
        vault_id = v_res.data["data"]["_id"]
        self.assertEqual(v_res.data["data"]["status"], "In Progress")

        # Cannot claim before target met
        self.assertEqual(client_a.put(f"/api/vaults/{vault_id}/claim").status_code, status.HTTP_400_BAD_REQUEST)

        # Add cash to reach target -> auto-transitions to Target Met
        add_res = client_a.post(f"/api/vaults/{vault_id}/add-cash", {"amount": 800, "note": "Final deposit"}, format="json")
        self.assertEqual(add_res.status_code, status.HTTP_200_OK)
        self.assertEqual(add_res.data["data"]["status"], "Target Met")
        self.assertEqual(add_res.data["data"]["currentAllocated"], 1000.0)
        self.assertEqual(VaultContribution.objects.filter(vault_id=vault_id).count(), 2)

        # Claim succeeds; cannot claim twice or add cash to claimed vault
        claim_res = client_a.put(f"/api/vaults/{vault_id}/claim")
        self.assertEqual(claim_res.status_code, status.HTTP_200_OK)
        self.assertEqual(claim_res.data["data"]["status"], "Claimed")
        self.assertEqual(client_a.put(f"/api/vaults/{vault_id}/claim").status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(client_a.post(f"/api/vaults/{vault_id}/add-cash", {"amount": 50}, format="json").status_code, status.HTTP_400_BAD_REQUEST)

        # Update vault target above allocated resets Claimed -> In Progress
        upd_v = client_a.put(f"/api/vaults/{vault_id}", {"targetAmount": 1500}, format="json")
        self.assertEqual(upd_v.status_code, status.HTTP_200_OK)
        self.assertEqual(upd_v.data["data"]["status"], "In Progress")

        # Split & Collect: reject unbalanced split
        bad_split = client_a.post(
            "/api/split-collections",
            {
                "title": "Bad Split",
                "totalAmount": 100,
                "participants": [
                    {"person": p1, "shareAmount": 40},
                    {"person": p2, "shareAmount": 40},
                ],
            },
            format="json",
        )
        self.assertEqual(bad_split.status_code, status.HTTP_400_BAD_REQUEST)

        # Equal split of 100.00 across 3 participants -> 33.34, 33.33, 33.33
        eq_split = client_a.post(
            "/api/split-collections",
            {
                "title": "Team Lunch",
                "totalAmount": 100.00,
                "splitMode": "equal",
                "participants": [
                    {"person": p1},
                    {"person": p2},
                    {"person": p3},
                ],
            },
            format="json",
        )
        self.assertEqual(eq_split.status_code, status.HTTP_201_CREATED, eq_split.data)
        split_data = eq_split.data["data"]
        shares = [p["shareAmount"] for p in split_data["participants"]]
        self.assertEqual(shares, [Decimal("33.34"), Decimal("33.33"), Decimal("33.33")])
        # Verify JSON wire format serializes as exact numeric values
        wire_shares = [p["shareAmount"] for p in json.loads(eq_split.content)["data"]["participants"]]
        self.assertEqual(wire_shares, [33.34, 33.33, 33.33])

        # Mark first participant paid
        part_id = split_data["participants"][0]["_id"]
        mark_paid = client_a.put(
            f"/api/split-collections/{split_data['_id']}/participants/{part_id}/status",
            {"status": "Paid"},
            format="json",
        )
        self.assertEqual(mark_paid.status_code, status.HTTP_200_OK)
        self.assertEqual(mark_paid.data["data"]["participants"][0]["status"], "Paid")

        # Planner CRUD + complete
        plan_res = client_a.post(
            "/api/plans",
            {
                "activityType": "Collection",
                "amount": 250.50,
                "scheduledDate": "2026-12-30",
                "party": p1,
                "notes": "Year-end invoice",
            },
            format="json",
        )
        self.assertEqual(plan_res.status_code, status.HTTP_201_CREATED)
        plan_id = plan_res.data["data"]["_id"]
        comp = client_a.put(f"/api/plans/{plan_id}/complete", {"status": "Completed"}, format="json")
        self.assertEqual(comp.status_code, status.HTTP_200_OK)
        self.assertEqual(comp.data["data"]["status"], "Completed")

        # Dashboard summary accuracy & isolation (pure Decimal precision)
        dash_res = client_a.get("/api/dashboard")
        dash_a = dash_res.data["data"]
        self.assertEqual(dash_a["transactions"]["totalIncome"], Decimal("150.30"))
        self.assertEqual(dash_a["transactions"]["totalExpenses"], Decimal("30.30"))
        self.assertEqual(dash_a["transactions"]["netFlow"], Decimal("120.00"))
        self.assertEqual(dash_a["vaults"]["totalAllocated"], Decimal("1000.00"))
        self.assertEqual(dash_a["splitCollections"]["totalCollected"], Decimal("33.34"))
        self.assertEqual(dash_a["splitCollections"]["totalPending"], Decimal("66.66"))
        self.assertEqual(dash_a["planner"]["completedCount"], 1)

        # Wire JSON format encodes cleanly as numeric values
        dash_wire = json.loads(dash_res.content)["data"]
        self.assertEqual(dash_wire["transactions"]["netFlow"], 120.0)

        # Contact individual transaction history + cross-user isolation
        p1_tx = client_a.get(f"/api/people/{p1}/transactions")
        self.assertEqual(p1_tx.status_code, status.HTTP_200_OK)
        self.assertEqual(p1_tx.data["count"], 2)
        self.assertEqual(client_b.get(f"/api/people/{p1}/transactions").status_code, status.HTTP_404_NOT_FOUND)

        # Optional pagination on transactions
        paged = client_a.get("/api/transactions?page=1&page_size=2")
        self.assertEqual(paged.status_code, status.HTTP_200_OK)
        self.assertEqual(paged.data["count"], 3)
        self.assertEqual(len(paged.data["data"]), 2)
        self.assertEqual(paged.data["page"], 1)
        self.assertEqual(paged.data["totalPages"], 2)
        self.assertEqual(paged.data["next"], 2)
        self.assertEqual(client_a.get("/api/transactions?page=0").status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(client_a.get("/api/transactions?page_size=500").status_code, status.HTTP_400_BAD_REQUEST)

        # Vault contributions history endpoint + detail payload
        v_detail = client_a.get(f"/api/vaults/{vault_id}")
        self.assertEqual(v_detail.status_code, status.HTTP_200_OK)
        self.assertEqual(len(v_detail.data["data"]["contributions"]), 2)
        v_contribs = client_a.get(f"/api/vaults/{vault_id}/contributions")
        self.assertEqual(v_contribs.status_code, status.HTTP_200_OK)
        self.assertEqual(v_contribs.data["count"], 2)

        # Deleting a person referenced in a split collection returns clean 400 (ProtectedError handled)
        prot_del = client_a.delete(f"/api/people/{p1}")
        self.assertEqual(prot_del.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(prot_del.data["success"])

        # After deleting split collection, deleting p1 succeeds and sets party=NULL on Transaction & Plan
        self.assertEqual(client_a.delete(f"/api/split-collections/{split_data['_id']}").status_code, status.HTTP_200_OK)
        self.assertEqual(client_a.delete(f"/api/people/{p1}").status_code, status.HTTP_200_OK)
        tx1_after = client_a.get(f"/api/transactions/{t1.data['data']['_id']}").data["data"]
        self.assertIsNone(tx1_after["party"])
        plan_after = client_a.get(f"/api/plans/{plan_id}").data["data"]
        self.assertIsNone(plan_after["party"])

        # Edit & delete transaction, plan, and vault
        tx_id = t1.data["data"]["_id"]
        upd_tx = client_a.put(f"/api/transactions/{tx_id}", {"amount": 125.00, "notes": "Updated Invoice A"}, format="json")
        self.assertEqual(upd_tx.status_code, status.HTTP_200_OK)
        self.assertEqual(upd_tx.data["data"]["amount"], Decimal("125.00"))
        self.assertEqual(client_a.delete(f"/api/transactions/{tx_id}").status_code, status.HTTP_200_OK)

        upd_plan = client_a.put(f"/api/plans/{plan_id}", {"amount": 300.00, "notes": "Updated Plan"}, format="json")
        self.assertEqual(upd_plan.status_code, status.HTTP_200_OK)
        self.assertEqual(client_a.delete(f"/api/plans/{plan_id}").status_code, status.HTTP_200_OK)

        self.assertEqual(client_a.delete(f"/api/vaults/{vault_id}").status_code, status.HTTP_200_OK)

        # Invalid UUIDs and invalid inputs return clean 404/400 envelopes
        self.assertEqual(client_a.get("/api/people/not-a-uuid").status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(client_a.get("/api/transactions/not-a-uuid").status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(client_a.post("/api/transactions", {"type": "Bogus", "amount": 10}, format="json").status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(client_a.post("/api/vaults", {"name": "Bad", "targetAmount": 100, "currentAllocated": -5}, format="json").status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(client_a.put("/api/auth/profile", {"currency": "INVALID"}, format="json").status_code, status.HTTP_400_BAD_REQUEST)

        dash_b = client_b.get("/api/dashboard").data["data"]
        self.assertEqual(dash_b["transactions"]["count"], 0)
        self.assertEqual(dash_b["vaults"]["count"], 0)
        self.assertEqual(dash_b["splitCollections"]["count"], 0)
