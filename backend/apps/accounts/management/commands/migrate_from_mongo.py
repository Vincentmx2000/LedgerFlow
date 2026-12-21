"""
Safe, repeatable, read-only MongoDB -> MySQL 8 data migration command.

Usage:
    # From live MongoDB (read-only; never modifies MongoDB):
    python manage.py migrate_from_mongo --uri mongodb://127.0.0.1:27017/ledgerflow --report migration_report.json

    # From mongoexport JSON files directory:
    python manage.py migrate_from_mongo --json-dir ./mongo_backup --dry-run

Expected collections / filenames:
    users, roles, people, transactions, vaults, splitcollections, plans
"""
from datetime import datetime, timezone as dt_timezone
from decimal import Decimal
import json
import os
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.common.parsers import parse_decimal, parse_iso_datetime
from apps.people.models import Person, Role, VALID_GROUP_NAMES
from apps.planner.models import PaymentPlan, VALID_ACTIVITY_TYPES, VALID_PLAN_STATUSES
from apps.split_collections.models import SplitCollection, SplitParticipant
from apps.transactions.models import Transaction, VALID_TRANSACTION_TYPES
from apps.vaults.models import Vault, VALID_VAULT_STATUSES


def _extract_id(value):
    if value is None:
        return None
    if isinstance(value, dict) and "$oid" in value:
        return str(value["$oid"])
    return str(value)


def _extract_dt(value):
    if value is None:
        return timezone.now()
    if isinstance(value, dict) and "$date" in value:
        value = value["$date"]
        if isinstance(value, dict) and "$numberLong" in value:
            ms = int(value["$numberLong"])
            return datetime.fromtimestamp(ms / 1000.0, tz=dt_timezone.utc)
    if isinstance(value, datetime):
        return timezone.make_aware(value, dt_timezone.utc) if timezone.is_naive(value) else value
    parsed = parse_iso_datetime(value)
    return parsed if parsed is not None else timezone.now()


def _preserve_timestamps(model_cls, pk, doc):
    updates = {}
    if doc.get("createdAt") is not None:
        updates["created_at"] = _extract_dt(doc["createdAt"])
    if doc.get("updatedAt") is not None:
        updates["updated_at"] = _extract_dt(doc["updatedAt"])
    if updates:
        model_cls.objects.filter(pk=pk).update(**updates)


def _load_json_collection(json_dir: Path, names):
    for name in names:
        candidate = json_dir / f"{name}.json"
        if not candidate.exists():
            continue
        raw = candidate.read_text(encoding="utf-8").strip()
        if not raw:
            return []
        if raw.startswith("["):
            return json.loads(raw)
        # Support newline-delimited JSON produced by default mongoexport
        return [json.loads(line) for line in raw.splitlines() if line.strip()]
    return []


class Command(BaseCommand):
    help = "Safely import existing LedgerFlow MongoDB records into MySQL 8 (read-only on MongoDB, idempotent on MySQL)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--uri",
            dest="uri",
            default=os.environ.get("MONGO_URI", ""),
            help="Read-only MongoDB connection URI (defaults to MONGO_URI env var).",
        )
        parser.add_argument(
            "--json-dir",
            dest="json_dir",
            default="",
            help="Path to directory containing mongoexport JSON files instead of live MongoDB.",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Validate records and generate report without committing writes to MySQL.",
        )
        parser.add_argument(
            "--report",
            dest="report",
            default="migration_report.json",
            help="Path to write JSON migration summary report.",
        )

    def handle(self, *args, **options):
        uri = options["uri"]
        json_dir = options["json_dir"]
        dry_run = options["dry_run"]
        report_path = Path(options["report"])

        if not uri and not json_dir:
            raise CommandError(
                "Provide either --uri <MONGO_URI> (or set MONGO_URI env var) or --json-dir <path>."
            )

        collections = self._load_source(uri, json_dir)

        report = {
            "mode": "dry-run" if dry_run else "commit",
            "source": f"json:{json_dir}" if json_dir else "mongodb",
            "started_at": timezone.now().isoformat(),
            "stats": {},
            "errors": [],
        }

        def _bump(key, bucket):
            report["stats"].setdefault(key, {"created": 0, "skipped_existing": 0, "failed": 0})
            report["stats"][key][bucket] += 1

        try:
            with transaction.atomic():
                user_map = {}
                person_map = {}

                # 1. Users
                for doc in collections["users"]:
                    mongo_id = _extract_id(doc.get("_id"))
                    email = (doc.get("email") or "").strip().lower()
                    if not mongo_id or not email:
                        _bump("users", "failed")
                        report["errors"].append(f"User missing _id or email: {mongo_id}")
                        continue

                    existing = User.objects.filter(legacy_mongo_id=mongo_id).first() or User.objects.filter(email=email).first()
                    if existing:
                        if not existing.legacy_mongo_id:
                            existing.legacy_mongo_id = mongo_id
                            existing.save(update_fields=["legacy_mongo_id"])
                        user_map[mongo_id] = existing
                        _bump("users", "skipped_existing")
                        continue

                    pw_hash = doc.get("password") or ""
                    user = User(
                        legacy_mongo_id=mongo_id,
                        name=(doc.get("name") or email.split("@")[0])[:60],
                        email=email,
                        currency=(doc.get("currency") or "INR").upper()[:3],
                    )
                    if pw_hash.startswith(("$2a$", "$2b$", "$2y$")):
                        user.password = f"mongo_bcrypt${pw_hash}"
                    else:
                        user.set_unusable_password()
                    user.save()
                    _preserve_timestamps(User, user.pk, doc)
                    user_map[mongo_id] = user
                    _bump("users", "created")

                # 2. Roles
                for doc in collections["roles"]:
                    mongo_id = _extract_id(doc.get("_id"))
                    user = user_map.get(_extract_id(doc.get("user")))
                    name = (doc.get("name") or "").strip()[:30]
                    if not mongo_id or not user or len(name) < 2:
                        _bump("roles", "failed")
                        continue

                    existing = Role.objects.filter(legacy_mongo_id=mongo_id).first() or Role.objects.filter(
                        user=user, normalized_name=name.lower()
                    ).first()
                    if existing:
                        _bump("roles", "skipped_existing")
                        continue

                    role = Role.objects.create(legacy_mongo_id=mongo_id, user=user, name=name)
                    _preserve_timestamps(Role, role.pk, doc)
                    _bump("roles", "created")

                # 3. People
                for doc in collections["people"]:
                    mongo_id = _extract_id(doc.get("_id"))
                    user = user_map.get(_extract_id(doc.get("user")))
                    if not mongo_id or not user:
                        _bump("people", "failed")
                        continue

                    existing = Person.objects.filter(legacy_mongo_id=mongo_id).first()
                    if existing:
                        person_map[mongo_id] = existing
                        _bump("people", "skipped_existing")
                        continue

                    raw_phone = doc.get("phone") or doc.get("mobile") or "0000000000"
                    group = doc.get("group") if doc.get("group") in VALID_GROUP_NAMES else "No Group"
                    person = Person.objects.create(
                        legacy_mongo_id=mongo_id,
                        user=user,
                        name=(doc.get("name") or "Unnamed Contact")[:100],
                        role=(doc.get("role") or doc.get("type") or "Customer")[:30],
                        company_name=(doc.get("companyName") or "")[:150],
                        phone=str(raw_phone),
                        email=(doc.get("email") or "").strip().lower(),
                        group=group,
                        address=(doc.get("address") or "")[:300],
                    )
                    _preserve_timestamps(Person, person.pk, doc)
                    person_map[mongo_id] = person
                    _bump("people", "created")

                # 4. Transactions
                for doc in collections["transactions"]:
                    mongo_id = _extract_id(doc.get("_id"))
                    user = user_map.get(_extract_id(doc.get("user")))
                    tx_type = doc.get("type")
                    amount = parse_decimal(doc.get("amount"))
                    if not mongo_id or not user or tx_type not in VALID_TRANSACTION_TYPES or not amount or amount <= Decimal("0.00"):
                        _bump("transactions", "failed")
                        report["errors"].append(f"Invalid transaction skipped: {mongo_id}")
                        continue

                    if Transaction.objects.filter(legacy_mongo_id=mongo_id).exists():
                        _bump("transactions", "skipped_existing")
                        continue

                    party = person_map.get(_extract_id(doc.get("party")))
                    tx = Transaction.objects.create(
                        legacy_mongo_id=mongo_id,
                        user=user,
                        type=tx_type,
                        party=party,
                        amount=amount,
                        date=_extract_dt(doc.get("date")),
                        notes=(doc.get("notes") or "").strip(),
                    )
                    _preserve_timestamps(Transaction, tx.pk, doc)
                    _bump("transactions", "created")

                # 5. Vaults
                for doc in collections["vaults"]:
                    mongo_id = _extract_id(doc.get("_id"))
                    user = user_map.get(_extract_id(doc.get("user")))
                    target = parse_decimal(doc.get("targetAmount"))
                    allocated = parse_decimal(doc.get("currentAllocated"), default=Decimal("0.00"))
                    status_val = doc.get("status") if doc.get("status") in VALID_VAULT_STATUSES else "In Progress"
                    if not mongo_id or not user or not target or target <= Decimal("0.00"):
                        _bump("vaults", "failed")
                        continue

                    if Vault.objects.filter(legacy_mongo_id=mongo_id).exists():
                        _bump("vaults", "skipped_existing")
                        continue

                    vault = Vault.objects.create(
                        legacy_mongo_id=mongo_id,
                        user=user,
                        name=(doc.get("name") or "Savings Vault")[:100],
                        target_amount=target,
                        description=(doc.get("description") or "").strip(),
                        current_allocated=max(Decimal("0.00"), allocated),
                        status=status_val,
                    )
                    _preserve_timestamps(Vault, vault.pk, doc)
                    _bump("vaults", "created")

                # 6. Split Collections & Participants
                for doc in collections["splitcollections"]:
                    mongo_id = _extract_id(doc.get("_id"))
                    user = user_map.get(_extract_id(doc.get("user")))
                    total = parse_decimal(doc.get("totalAmount"))
                    if not mongo_id or not user or not total or total <= Decimal("0.00"):
                        _bump("split_collections", "failed")
                        continue

                    if SplitCollection.objects.filter(legacy_mongo_id=mongo_id).exists():
                        _bump("split_collections", "skipped_existing")
                        continue

                    coll = SplitCollection.objects.create(
                        legacy_mongo_id=mongo_id,
                        user=user,
                        title=(doc.get("title") or "Split Collection")[:120],
                        total_amount=total,
                        date=_extract_dt(doc.get("date")),
                    )
                    _preserve_timestamps(SplitCollection, coll.pk, doc)
                    _bump("split_collections", "created")

                    for p_doc in doc.get("participants") or []:
                        p_id = _extract_id(p_doc.get("_id"))
                        person = person_map.get(_extract_id(p_doc.get("person")))
                        share = parse_decimal(p_doc.get("shareAmount"), default=Decimal("0.00"))
                        if not person or share < Decimal("0.00"):
                            _bump("split_participants", "failed")
                            continue
                        if p_id and SplitParticipant.objects.filter(legacy_mongo_id=p_id).exists():
                            _bump("split_participants", "skipped_existing")
                            continue
                        SplitParticipant.objects.create(
                            legacy_mongo_id=p_id,
                            collection=coll,
                            person=person,
                            share_amount=share,
                            status="Paid" if p_doc.get("status") == "Paid" else "Pending",
                        )
                        _bump("split_participants", "created")

                # 7. Payment Plans
                for doc in collections["plans"]:
                    mongo_id = _extract_id(doc.get("_id"))
                    user = user_map.get(_extract_id(doc.get("user")))
                    atype = doc.get("activityType")
                    amount = parse_decimal(doc.get("amount"))
                    st = doc.get("status") if doc.get("status") in VALID_PLAN_STATUSES else "Upcoming"
                    if not mongo_id or not user or atype not in VALID_ACTIVITY_TYPES or not amount or amount <= Decimal("0.00"):
                        _bump("plans", "failed")
                        continue

                    if PaymentPlan.objects.filter(legacy_mongo_id=mongo_id).exists():
                        _bump("plans", "skipped_existing")
                        continue

                    party = person_map.get(_extract_id(doc.get("party")))
                    plan = PaymentPlan.objects.create(
                        legacy_mongo_id=mongo_id,
                        user=user,
                        activity_type=atype,
                        amount=amount,
                        scheduled_date=_extract_dt(doc.get("scheduledDate")),
                        party=party,
                        notes=(doc.get("notes") or "").strip(),
                        status=st,
                    )
                    _preserve_timestamps(PaymentPlan, plan.pk, doc)
                    _bump("plans", "created")

                if dry_run:
                    transaction.set_rollback(True)
        finally:
            report["finished_at"] = timezone.now().isoformat()
            report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

        self.stdout.write(
            self.style.SUCCESS(
                f"Migration {'dry-run' if dry_run else 'completed'}. Report written to {report_path}"
            )
        )
        self.stdout.write(json.dumps(report["stats"], indent=2))

    def _load_source(self, uri, json_dir):
        if json_dir:
            base = Path(json_dir)
            if not base.exists():
                raise CommandError(f"JSON directory does not exist: {base}")
            return {
                "users": _load_json_collection(base, ["users"]),
                "roles": _load_json_collection(base, ["roles"]),
                "people": _load_json_collection(base, ["people", "persons"]),
                "transactions": _load_json_collection(base, ["transactions"]),
                "vaults": _load_json_collection(base, ["vaults"]),
                "splitcollections": _load_json_collection(base, ["splitcollections", "split_collections"]),
                "plans": _load_json_collection(base, ["plans"]),
            }

        try:
            from pymongo import MongoClient
        except ImportError as exc:
            raise CommandError("pymongo is required for live MongoDB migration.") from exc

        client = MongoClient(uri, serverSelectionTimeoutMS=5000)
        db = client.get_default_database()
        if db is None:
            db = client["ledgerflow"]
        return {
            "users": list(db["users"].find({})),
            "roles": list(db["roles"].find({})),
            "people": list(db["people"].find({})),
            "transactions": list(db["transactions"].find({})),
            "vaults": list(db["vaults"].find({})),
            "splitcollections": list(db["splitcollections"].find({})),
            "plans": list(db["plans"].find({})),
        }

