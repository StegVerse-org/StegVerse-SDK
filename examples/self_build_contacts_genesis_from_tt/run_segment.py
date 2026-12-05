#!/usr/bin/env python3
"""The contacts genesis segment driver. It runs the segment on the
fixture KV build from generate_build.py:

- an ordinary ASK on the Assistant branch — a message to a named
  person — names BUSINESS_CONTACTS as its object, and per the table's
  requirement rule the CONTACTS GENESIS is generated at that moment:
  a new chain whose first prev is the KV genesis digest and whose
  genesis payload cites the ask's receipt;
- communication crossings of several forms accumulate on the contacts
  chain, and the contact records are a fold of that chain at query
  time (fold_contacts below; the replay re-implements it);
- two crossings stand as FACTS (an order and an invoice, disposition
  'fact') and do not escalate anything; then an invoice arrives as a
  PAYABLE TO ACT ON (disposition 'act') and the escalation predicate
  fires exactly there;
- the CRM GENESIS generates bound to the CONTACTS genesis (the CRM
  chain's first prev is the contacts genesis digest, not the KV
  genesis), citing the trigger entry and the inherited state digest;
- the CRM opens with the contacts record as its initial state: the
  inheritance act carries the derived leads, and the CRM is generated
  by the W-1 generator (vendored byte-identical) from an intake
  DERIVED from the accumulated record — no data is re-entered anywhere.

INVOICING, the bystander capability shipped in the same register, is
never required and must stand genesis-free at segment close.
Deterministic: fixed timestamps, no wall clock, no randomness.
Standard library only."""
import hashlib, importlib.util, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from generate_build import TABLE, build, build_chain, entry_hash, write_chain
def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')

VENDOR_GENERATOR = os.path.join(HERE, 'vendor', 'generate_crm.py')
VENDOR_SHA256 = '270a09281944bb2d59a9d656d03c0567279c6cdaa9cf77d37f18d03042523afb'
def load_w1_generator():
    spec = importlib.util.spec_from_file_location('w1_generate_crm', VENDOR_GENERATOR)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod.generate

ASK_PAYLOAD = {"kind": "ask", "act_kind": "message_request", "actor": "user",
               "to": "Marta Iversen", "context": "advisory", "channel": "email",
               "capability_required": "BUSINESS_CONTACTS",
               "summary": "Send a message to Marta Iversen about the Q1 advisory kickoff",
               "ts": "2026-12-05T09:00:00Z"}

CROSSINGS = [
 {"kind": "communication", "form": "message", "direction": "out", "contact": "Marta Iversen",
  "context": "advisory", "channel": "email",
  "summary": "Q1 advisory kickoff message sent", "ts": "2026-12-05T09:05:00Z"},
 {"kind": "communication", "form": "message", "direction": "in", "contact": "Tomas Rey",
  "context": "advisory", "channel": "email",
  "summary": "Tomas replied on the advisory thread", "ts": "2026-12-05T09:20:00Z"},
 {"kind": "communication", "form": "referral", "contact": "Priya Nair",
  "referred_by": "Marta Iversen", "context": "advisory",
  "summary": "Marta referred Priya for advisory work", "ts": "2026-12-05T10:15:00Z"},
 {"kind": "communication", "form": "order", "disposition": "fact", "contact": "Marta Iversen",
  "context": "advisory", "amount_cents": 180000,
  "summary": "Marta's earlier order, settled before this record; kept about the contact",
  "ts": "2026-12-05T11:00:00Z"},
 {"kind": "communication", "form": "invoice", "disposition": "fact", "contact": "Tomas Rey",
  "context": "advisory", "amount_cents": 42000,
  "summary": "Tomas's invoice for transcription, already paid; kept about the contact",
  "ts": "2026-12-05T12:30:00Z"},
 {"kind": "communication", "form": "invoice", "disposition": "act", "contact": "Priya Nair",
  "context": "workshops", "amount_cents": 265000, "due": "2026-12-12",
  "summary": "Invoice INV-1042 from Priya Nair (Nair Studio) for workshop venue hire — a payable the holder must act on",
  "ts": "2026-12-05T13:45:00Z"},
]
TRIGGER_FORMS = ('order', 'invoice', 'payable')

def fold_contacts(entries):
    """The contacts derivation of the table, as a fold of the contacts
    chain: per-contact records in first-appearance order, plus the
    record's context list. The replay re-implements this independently."""
    contacts, order, contexts_all = {}, [], []
    for e in entries:
        p = e['payload']
        if p.get('kind') != 'communication': continue
        name = p['contact']
        if name not in contacts:
            contacts[name] = {'contact': name, 'contexts': [], 'channels': [], 'referred_by': [],
                              'crossings': {}, 'amounts_cents': {}, 'last_contact_ts': None,
                              'operational_crossings': []}
            order.append(name)
        r = contacts[name]
        if p['context'] not in r['contexts']: r['contexts'].append(p['context'])
        if p['context'] not in contexts_all: contexts_all.append(p['context'])
        if p.get('channel') and p['channel'] not in r['channels']: r['channels'].append(p['channel'])
        if p.get('referred_by') and p['referred_by'] not in r['referred_by']: r['referred_by'].append(p['referred_by'])
        r['crossings'][p['form']] = r['crossings'].get(p['form'], 0) + 1
        if p.get('amount_cents') is not None:
            r['amounts_cents'][p['form']] = r['amounts_cents'].get(p['form'], 0) + p['amount_cents']
        r['last_contact_ts'] = p['ts']
        if p.get('disposition') == 'act': r['operational_crossings'].append(e['hash'])
    return {'contacts': [contacts[n] for n in order], 'contexts': contexts_all}

def find_trigger(entries):
    """The escalation predicate, applied as written: the first entry
    after the genesis with form in {order, invoice, payable} and
    disposition == 'act'. Returns (index, entry) or (None, None)."""
    for i, e in enumerate(entries):
        p = e['payload']
        if p.get('kind') == 'communication' and p.get('form') in TRIGGER_FORMS and p.get('disposition') == 'act':
            return i, e
    return None, None

def derive_leads(derivation):
    return [{'lead': f'L-{i + 1}', 'contact': c['contact'], 'unit': c['contexts'][0],
             'agent': TABLE['owner']['id'], 'stage': 'contacted'}
            for i, c in enumerate(derivation['contacts'])]

def derive_intake(derivation, holder):
    """The CRM's intake, derived from the accumulated record per the
    table's intake derivation: units from the record's contexts,
    the owner as sole agent, the standing forms for the rest."""
    sf = TABLE['crm_standing_forms']
    units = [{'id': ctx, 'name': ctx, 'commission': dict(sf['commission_defaults'])}
             for ctx in derivation['contexts']]
    body = {
        'agents': [{'id': TABLE['owner']['id'], 'name': TABLE['owner']['name'],
                    'units': [u['id'] for u in units]}],
        'automation_rules': sf['automation_rules'],
        'business_units': units,
        'commission_derivation': sf['commission_derivation'],
        'company': {'name': holder,
                    'owner': 'the accumulated contacts record (the intake is a derivation at escalation, not a cold-start form)'},
        'follow_up_cadence_days': sf['follow_up_cadence_days'],
        'generation': 'GEN 01 (derived at escalation)',
        'kv_id': TABLE['kv_id'],
        'payout_terms': sf['payout_terms'],
        'pipeline': sf['pipeline'],
    }
    intake = dict(body)
    intake['intake_digest'] = 'sha256:' + hashlib.sha256(canon(body)).hexdigest()
    return intake

def run_segment():
    kv, assistant, kv_genesis = build()
    build_close = {'kv_entries': len(kv), 'kv_head': kv[-1]['hash'],
                   'assistant_entries': len(assistant), 'assistant_head': assistant[-1]['hash'],
                   'capability_geneses': []}
    # The ask: appended to the Assistant branch built by the seed rule.
    assistant = build_chain([assistant[0]['payload'], ASK_PAYLOAD], kv_genesis)
    ask_entry = assistant[-1]
    # The contacts genesis, generated by the ask at its moment.
    contacts_genesis_payload = {
        "kind": "capability_genesis", "capability": "BUSINESS_CONTACTS",
        "kv_genesis": kv_genesis, "table_digest": TABLE['table_digest'],
        "requiring_act": {"chain": "assistant", "entry_hash": ask_entry['hash'],
                          "act_kind": ASK_PAYLOAD['act_kind']},
        "seed": "fixture-kv/contacts/gen01", "ts": ASK_PAYLOAD['ts']}
    contacts = build_chain([contacts_genesis_payload] + CROSSINGS, kv_genesis)
    contacts_genesis = contacts[0]['hash']
    # The escalation: fold through the trigger, inclusive.
    trig_idx, trigger = find_trigger(contacts)
    assert trigger is not None, 'the fixture must escalate'
    derivation = fold_contacts(contacts[:trig_idx + 1])
    derivation['escalation'] = {'triggered': True, 'trigger_entry': trigger['hash'],
                                'trigger_form': trigger['payload']['form'],
                                'trigger_contact': trigger['payload']['contact']}
    inherited_digest = hashlib.sha256(canon(derivation)).hexdigest()
    leads = derive_leads(derivation)
    intake = derive_intake(derivation, kv[0]['payload']['holder'])
    crm = load_w1_generator()(intake)
    # The CRM genesis, bound to the contacts genesis.
    crm_genesis_payload = {
        "kind": "capability_genesis", "capability": "CRM",
        "bound_to": contacts_genesis, "contacts_genesis": contacts_genesis,
        "kv_genesis": kv_genesis,
        "escalation_trigger": trigger['hash'],
        "inherited_state_digest": inherited_digest,
        "seed": "fixture-kv/crm/gen01", "ts": trigger['payload']['ts']}
    crm_chain = build_chain([
        crm_genesis_payload,
        {"kind": "crm_inherited_state", "contacts_derivation_digest": inherited_digest,
         "leads": leads,
         "note": "the CRM opens with the contacts record as its initial state; nothing was re-entered",
         "ts": "2026-12-05T13:46:00Z"},
        {"kind": "crm_generated", "actor": "assistant",
         "intake_digest": intake['intake_digest'],
         "intake_source": "derived from the accumulated contacts record at escalation",
         "crm_digest": crm['crm_digest'], "ts": "2026-12-05T13:47:00Z"},
    ], contacts_genesis)
    return {'kv': kv, 'assistant': assistant, 'contacts': contacts, 'crm_chain': crm_chain,
            'kv_genesis': kv_genesis, 'contacts_genesis': contacts_genesis,
            'crm_genesis': crm_chain[0]['hash'], 'build_close': build_close,
            'ask_entry': ask_entry, 'trigger': trigger, 'derivation': derivation,
            'inherited_digest': inherited_digest, 'leads': leads,
            'intake': intake, 'crm': crm}

def chain_record(name, chain):
    path = os.path.join(HERE, 'crossings', name)
    return {"file": f"crossings/{name}", "entries": len(chain), "head": chain[-1]['hash'],
            "file_sha256": hashlib.sha256(open(path, 'rb').read()).hexdigest()}

def main():
    s = run_segment()
    for name, chain in [('kv_chain.jsonl', s['kv']), ('assistant_chain.jsonl', s['assistant']),
                        ('contacts_chain.jsonl', s['contacts']), ('crm_chain.jsonl', s['crm_chain'])]:
        write_chain(name, chain)
    crm_path = os.path.join(HERE, 'generated', 'crm.json')
    os.makedirs(os.path.dirname(crm_path), exist_ok=True)
    with open(crm_path, 'w') as f:
        f.write(json.dumps(s['crm'], indent=1, sort_keys=True) + '\n')
    fact_before = [e['hash'] for e in s['contacts']
                   if e['payload'].get('disposition') == 'fact']
    segment = {
     "segment": "CONTACTS GENESIS PROOF GEN 01 — shipping is not birth; the genesis escalation (contacts, then CRM)",
     "parent_item": "QUEUE__WORK__COMPANY__KV__CAPABILITY__PROOFS__01 GEN 07 (the genesis escalation; census row business-contacts; W-1 read in the escalation light)",
     "claim": "a KV build ships with a capability as governing elements and installation installs the build, not the birth: the capability's genesis receipt is generated at the moment of the requiring act, bound to the KV genesis, and a never-required capability stands as nothing in the KV; and when the born contacts record crosses the escalation predicate, the CRM genesis generates bound to the contacts genesis, inheriting the contacts record as its initial state — its intake is that accumulation, derived, never re-entered",
     "table_digest": TABLE['table_digest'],
     "initial_state": {"phase": "build close (installation)", **s['build_close'],
                       "shipped_capabilities": [c['id'] for c in TABLE['shipped_capabilities']],
                       "note": "both shipped capabilities unborn at build close: no capability genesis in any chain"},
     "lineage": {"kv_genesis": s['kv_genesis'], "contacts_genesis": s['contacts_genesis'],
                 "crm_genesis": s['crm_genesis'],
                 "order": "KV genesis <- contacts genesis <- CRM genesis"},
     "crossings": {
       "kv_trunk": chain_record('kv_chain.jsonl', s['kv']),
       "assistant_branch": chain_record('assistant_chain.jsonl', s['assistant']),
       "contacts_chain": chain_record('contacts_chain.jsonl', s['contacts']),
       "crm_chain": chain_record('crm_chain.jsonl', s['crm_chain'])},
     "ask": {"entry_hash": s['ask_entry']['hash'], "act_kind": ASK_PAYLOAD['act_kind'],
             "to": ASK_PAYLOAD['to'], "capability_required": ASK_PAYLOAD['capability_required'],
             "contacts_genesis_cites_it": s['contacts'][0]['payload']['requiring_act']['entry_hash'] == s['ask_entry']['hash']},
     "contacts": {"crossings": len(CROSSINGS),
                  "derivation_at_escalation": s['derivation'],
                  "inherited_state_digest": s['inherited_digest']},
     "escalation": {"trigger_entry": s['trigger']['hash'],
                    "trigger_form": s['trigger']['payload']['form'],
                    "trigger_disposition": s['trigger']['payload']['disposition'],
                    "trigger_contact": s['trigger']['payload']['contact'],
                    "fact_crossings_before_trigger": fact_before},
     "crm": {"intake_digest": s['intake']['intake_digest'],
             "intake_source": "derived from the accumulated contacts record at escalation",
             "crm_digest": s['crm']['crm_digest'], "leads": s['leads'],
             "generator": "vendor/generate_crm.py, byte-identical to ~/workspace/crm-proof/generate_crm.py (sha256 270a0928...23afb)"},
     "bystander": {"capability": "INVOICING", "genesis_at_close": None,
                   "note": "shipped in the same register, never required: no genesis in any chain at segment close"},
     "final_state": {"kv_entries": len(s['kv']), "kv_head": s['kv'][-1]['hash'],
                     "assistant_entries": len(s['assistant']), "assistant_head": s['assistant'][-1]['hash'],
                     "contacts_entries": len(s['contacts']), "contacts_head": s['contacts'][-1]['hash'],
                     "crm_entries": len(s['crm_chain']), "crm_head": s['crm_chain'][-1]['hash']},
     "verdict": "CONTACTS GENESIS REPLAY: PENDING (asserted by run_proof.py)",
    }
    with open(os.path.join(HERE, 'segment.json'), 'w') as f:
        f.write(json.dumps(segment, indent=1, ensure_ascii=False) + "\n")
    print(f"contacts genesis {s['contacts_genesis']}")
    print(f"escalation trigger {s['trigger']['hash']} ({s['trigger']['payload']['form']}, disposition act)")
    print(f"crm genesis {s['crm_genesis']}; crm {s['crm']['crm_digest']}")
    print("segment written; verdict is asserted by run_proof.py")

if __name__ == '__main__':
    main()
