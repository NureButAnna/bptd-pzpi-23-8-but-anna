import argparse
import os

from avalanche import avalanche, single_bit_flip
from hash_function import HashFunction, SUPPORTED_BITS
from collider import collide_files


def cmd_hash(args):
    for path in args.files:
        data = open(path, "rb").read()
        ds = "  ".join(
            f"{b}: {HashFunction(b, data).binary()}" for b in SUPPORTED_BITS)
        print(f"{path} ({len(data)} B)  {ds}")


def cmd_collide(args):
    orig = open(args.original, "rb").read()
    mod = open(args.modified, "rb").read()
    r = collide_files(orig, mod, args.modified, args.bits)
    root, ext = os.path.splitext(args.modified)
    out = args.output or f"{root}_collision{ext}"
    open(out, "wb").write(r.data)
    fmt = f"0{args.bits}b"
    print(f"Метод:        {r.method}")
    print(f"Цільовий:     {format(r.target, fmt)}")
    print(f"Отриманий:    {format(r.digest, fmt)}")
    print(
        f"Спроб:        {r.attempts}   час: {r.seconds:.4f} с   nonce: {r.nonce}")
    print(f"Збережено:    {out}")


def cmd_avalanche(args):
    for b in SUPPORTED_BITS:
        r = avalanche(b, trials=args.n)
        print(f"{b} біт: середня зміна {r['mean_changed_percent']}%, "
              f"дайджест змінився у {r['digest_changed_percent']}% дослідів, "
              f"1 біт: {single_bit_flip(b, trials=args.n)}%, "
              f"вимога 30%: {'так' if r['requirement_30_percent'] else 'ні'}")


def main():
    p = argparse.ArgumentParser(description="ЛБ3: власна хеш-функція")
    sub = p.add_subparsers(required=True)
    h = sub.add_parser("hash")
    h.add_argument("files", nargs="+")
    h.set_defaults(fn=cmd_hash)
    c = sub.add_parser("collide")
    c.add_argument("original")
    c.add_argument("modified")
    c.add_argument("-b", "--bits", type=int, default=8, choices=SUPPORTED_BITS)
    c.add_argument("-o", "--output")
    c.set_defaults(fn=cmd_collide)
    a = sub.add_parser("avalanche")
    a.add_argument("-n", type=int, default=2000)
    a.set_defaults(fn=cmd_avalanche)
    args = p.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
