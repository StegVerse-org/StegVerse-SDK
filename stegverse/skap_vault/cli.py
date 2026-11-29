"""stegverse-skap-vault — the SKAP Vault component command.

  serve [--state DIR] [--port N]     stand the vault up
  issue <kv_id> [--state DIR]        issue a fresh single-use entry code
  enroll <name> [--state DIR]        enroll a component, print its token

The act surface itself is the production vault's HTTP surface
(/deposit /release /revoke /records /replay), unchanged.
"""
import argparse, os, sys


def main(argv=None):
    p = argparse.ArgumentParser(prog="stegverse-skap-vault")
    sub = p.add_subparsers(dest="cmd", required=True)
    ps = sub.add_parser("serve")
    ps.add_argument("--state", default=None)
    ps.add_argument("--port", type=int, default=8812)
    pi = sub.add_parser("issue")
    pi.add_argument("kv_id")
    pi.add_argument("--state", default=None)
    pe = sub.add_parser("enroll")
    pe.add_argument("name")
    pe.add_argument("--state", default=None)
    args = p.parse_args(argv)
    if args.state:
        os.environ["SKAPV_STATE"] = args.state
    if args.cmd == "serve":
        os.environ["SKAPV_PORT"] = str(args.port)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import vault
    if args.cmd == "issue":
        print(vault.issue_code(args.kv_id))
        return 0
    if args.cmd == "enroll":
        print(vault.enroll_component(args.name))
        return 0
    vault.main()
    return 0


if __name__ == "__main__":
    sys.exit(main())
