#!/usr/bin/env bash
# Deletes everything aws-up.sh created, so nothing keeps billing.
set -uo pipefail
export AWS_DEFAULT_REGION="${AWS_DEFAULT_REGION:-ap-southeast-2}" AWS_PAGER="" MSYS_NO_PATHCONV=1
STATE="$HOME/.leadflow-aws"; source "$STATE/ids.env" || exit 1
aws rds delete-db-instance --db-instance-identifier leadflow --skip-final-snapshot --delete-automated-backups >/dev/null
aws ec2 terminate-instances --instance-ids "$IID" >/dev/null && aws ec2 wait instance-terminated --instance-ids "$IID"
aws ec2 release-address --allocation-id "$ALLOC"
aws ec2 delete-key-pair --key-name leadflow
echo "Waiting for the database to delete..."; aws rds wait db-instance-deleted --db-instance-identifier leadflow
aws ec2 delete-security-group --group-id "$DBSG"; aws ec2 delete-security-group --group-id "$WEBSG"
rm -rf "$STATE"; echo "All resources deleted."
