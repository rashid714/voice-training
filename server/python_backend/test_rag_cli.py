"""
Simple CLI to add and query documents from the RAG store.

Usage:
  python test_rag_cli.py add --id doc1 --text "This is an example document"
  python test_rag_cli.py query --text "example" --k 3
"""
import argparse
import requests
import sys


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest='cmd')
    a = sub.add_parser('add')
    a.add_argument('--id')
    a.add_argument('--text', required=True)

    q = sub.add_parser('query')
    q.add_argument('--text', required=True)
    q.add_argument('--k', type=int, default=3)

    args = p.parse_args()
    server = 'http://localhost:3001'
    if args.cmd == 'add':
        payload = {'id': args.id, 'text': args.text}
        r = requests.post(server + '/api/rag/add', json=payload)
        print(r.status_code, r.text)
    elif args.cmd == 'query':
        payload = {'text': args.text, 'k': args.k}
        r = requests.post(server + '/api/rag/query', json=payload)
        print(r.status_code)
        print(r.json())
    else:
        p.print_help()


if __name__ == '__main__':
    main()
