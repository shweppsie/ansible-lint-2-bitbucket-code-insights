#!/usr/bin/env sh

# Note that this is sh and not bash!

set -euo pipefail

# remove any vault files as they can't be decrypted
find ./ -name vault.yml -delete

# remove any ansible configs which won't work here
find ./ -name ansible.cfg -delete

# make roles work with existing paths
export ANSIBLE_ROLES_PATH=/ansible/roles/

# check syntax
ansible-playbook -i inventories/prod/ --syntax-check site.yml

# run linting
ansible-lint site.yml -p | tee /tmp/out.txt

# push report to bitbucket
python3 upload.py --path-prepend /ansible/playbooks/servers/ /tmp/out.txt
