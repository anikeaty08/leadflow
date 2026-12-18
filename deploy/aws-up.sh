#!/usr/bin/env bash
# Creates the cheapest reasonable hosting in the default VPC:
#   1 x EC2 t3.micro (Ubuntu 24.04, 12 GB) + Elastic IP, 1 x RDS Postgres db.t4g.micro (single-AZ, 20 GB).
# No load balancer, no NAT gateway. Run deploy/aws-down.sh to delete everything.
set -euo pipefail
export AWS_DEFAULT_REGION="${AWS_DEFAULT_REGION:-ap-southeast-2}" AWS_PAGER="" MSYS_NO_PATHCONV=1
NAME=leadflow
STATE="$HOME/.leadflow-aws"; mkdir -p "$STATE"
[ -f "$STATE/ids.env" ] && { echo "Already created (see $STATE/ids.env). Run aws-down.sh first."; exit 1; }

VPC=$(aws ec2 describe-vpcs --filters Name=isDefault,Values=true --query 'Vpcs[0].VpcId' --output text)
MYIP=$(curl -s https://checkip.amazonaws.com | tr -d '\n')
DBPW=$(openssl rand -hex 16)

WEBSG=$(aws ec2 create-security-group --group-name $NAME-web --description "leadflow web" --vpc-id "$VPC" --query GroupId --output text)
DBSG=$(aws ec2 create-security-group --group-name $NAME-db --description "leadflow db" --vpc-id "$VPC" --query GroupId --output text)
aws ec2 authorize-security-group-ingress --group-id "$WEBSG" --ip-permissions \
  "IpProtocol=tcp,FromPort=80,ToPort=80,IpRanges=[{CidrIp=0.0.0.0/0}]" \
  "IpProtocol=tcp,FromPort=443,ToPort=443,IpRanges=[{CidrIp=0.0.0.0/0}]" \
  "IpProtocol=tcp,FromPort=22,ToPort=22,IpRanges=[{CidrIp=$MYIP/32,Description=admin-ssh}]" >/dev/null
aws ec2 authorize-security-group-ingress --group-id "$DBSG" --ip-permissions \
  "IpProtocol=tcp,FromPort=5432,ToPort=5432,UserIdGroupPairs=[{GroupId=$WEBSG}]" >/dev/null

aws rds create-db-instance --db-instance-identifier $NAME --db-instance-class db.t4g.micro --engine postgres \
  --allocated-storage 20 --storage-type gp3 --master-username leadflow --master-user-password "$DBPW" --db-name leadflow \
  --vpc-security-group-ids "$DBSG" --no-multi-az --no-publicly-accessible --backup-retention-period 1 \
  --storage-encrypted --no-enable-performance-insights --copy-tags-to-snapshot >/dev/null

aws ec2 create-key-pair --key-name $NAME --query KeyMaterial --output text > "$STATE/$NAME.pem"; chmod 600 "$STATE/$NAME.pem"
AMI=$(aws ec2 describe-images --owners 099720109477 --filters 'Name=name,Values=ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*' 'Name=state,Values=available' --query 'sort_by(Images,&CreationDate)[-1].ImageId' --output text)
IID=$(aws ec2 run-instances --image-id "$AMI" --instance-type t3.micro --key-name $NAME --security-group-ids "$WEBSG" \
  --block-device-mappings 'DeviceName=/dev/sda1,Ebs={VolumeSize=12,VolumeType=gp3}' \
  --tag-specifications "ResourceType=instance,Tags=[{Key=Name,Value=$NAME}]" --query 'Instances[0].InstanceId' --output text)
aws ec2 wait instance-running --instance-ids "$IID"
ALLOC=$(aws ec2 allocate-address --domain vpc --query AllocationId --output text)
aws ec2 associate-address --instance-id "$IID" --allocation-id "$ALLOC" >/dev/null
EIP=$(aws ec2 describe-addresses --allocation-ids "$ALLOC" --query 'Addresses[0].PublicIp' --output text)

cat > "$STATE/ids.env" <<IDS
VPC=$VPC
WEBSG=$WEBSG
DBSG=$DBSG
IID=$IID
ALLOC=$ALLOC
EIP=$EIP
DBPW=$DBPW
SITE=${EIP//./-}.sslip.io
IDS
echo "EC2 $IID at $EIP  ->  https://${EIP//./-}.sslip.io  (after deploy)"
echo "Waiting for the database (about 5-10 minutes)..."
aws rds wait db-instance-available --db-instance-identifier $NAME
aws rds describe-db-instances --db-instance-identifier $NAME --query 'DBInstances[0].Endpoint.Address' --output text > "$STATE/db-host.txt"
echo "RDS ready: $(cat "$STATE/db-host.txt")"
