#!/usr/bin/env sh

# Note that this is sh and not bash!

set -euo pipefail

if [ $# -ne 2 ]
then
	echo "Usage: $0 <directory to lint> <path to roles>"
	exit 2
fi

dir="${1:-}"
roles_path="${2:-}"

# remove any vault files as they can't be decrypted
find ./ -name vault.yml -delete

# remove any ansible configs which won't work here
find ./ -name ansible.cfg -delete

# make roles work with existing paths
export ANSIBLE_ROLES_PATH="${roles_path}"

# make sure we're in the correct dir
cd "${dir}"

# check syntax
ansible-playbook -i inventories/prod/ --syntax-check site.yml

# run linting
ansible-lint site.yml -p | tee /tmp/out.txt

# push report to bitbucket
/usr/local/bin/bitbucket_upload.py --path-prepend /ansible/playbooks/servers/ /tmp/out.txt
