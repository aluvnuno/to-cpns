import argparse
import getpass
import json
from pathlib import Path
from app import ROOT,set_password
from exam import Engine
from import_bank import import_original

if __name__=='__main__':
    p=argparse.ArgumentParser(description='Manajemen bank asli dan data privat SKD')
    p.add_argument('--private-dir',type=Path,default=ROOT/'private')
    sub=p.add_subparsers(dest='command',required=True)
    imp=sub.add_parser('import'); imp.add_argument('--json',type=Path,required=True); imp.add_argument('--pdf',type=Path,required=True); imp.add_argument('--version',required=True)
    sub.add_parser('password')
    backup=sub.add_parser('backup'); backup.add_argument('destination',type=Path)
    sub.add_parser('status')
    args=p.parse_args()
    try:
        if args.command=='password':
            password=getpass.getpass('Kata sandi baru (minimal 12 karakter): ')
            if password!=getpass.getpass('Ulangi kata sandi: '): raise ValueError('Kata sandi tidak sama.')
            set_password(args.private_dir,password); print('Kata sandi profil disimpan; sesi login lama tidak berlaku.')
        elif args.command=='import':
            report=import_original(args.private_dir,args.json,args.pdf,args.version); print(report['summary'])
        elif args.command=='backup':
            Engine(args.private_dir/'skd.sqlite3').backup(args.destination); print(f'Backup SQLite konsisten dibuat: {args.destination}')
        else: print(json.dumps(Engine(args.private_dir/'skd.sqlite3').config(),ensure_ascii=False,indent=2))
    except (ValueError,OSError) as error:
        p.exit(1,str(error)+'\n')
