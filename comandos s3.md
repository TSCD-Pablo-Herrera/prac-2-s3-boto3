# Comandos de S3 utilizados

Bucket en la región `us-west-2`. Los comandos usan la variable `BUCKET`.

```bash
BUCKET=tscd-s3-pabloherreragonzalezz
```

## Crear el bucket

```bash
aws s3api create-bucket --bucket $BUCKET --create-bucket-configuration LocationConstraint=us-west-2 --region us-west-2
```

Con `us-east-1` en los dos parámetros la orden falla con `InvalidLocationConstraint`: esa región no se admite como `LocationConstraint`.

## Listar

```bash
aws s3 ls
aws s3 ls s3://$BUCKET --recursive
```

## Subir

```bash
echo "hola, p2 s3" > hola_s3.txt
aws s3 cp hola_s3.txt s3://$BUCKET/hogar/hola_s3.txt

mkdir -p datos/2025/enero
echo "1,2,3" > datos/2025/enero/nums.csv
aws s3 sync datos/ s3://$BUCKET/datos/
```

## Descargar

```bash
aws s3 cp s3://$BUCKET/hogar/hola_s3.txt hola_descargado_s3.txt
cat hola_descargado_s3.txt
```

## Eliminar un objeto

```bash
aws s3 rm s3://$BUCKET/hogar/hola_s3.txt
```

## Versionado

```bash
aws s3api put-bucket-versioning --bucket $BUCKET --versioning-configuration Status=Enabled
aws s3api get-bucket-versioning --bucket $BUCKET

echo "2,4,6" > datos/2025/enero/nums.csv
aws s3 sync datos/ s3://$BUCKET/datos/

aws s3api list-object-versions --bucket $BUCKET
aws s3api list-object-versions --bucket $BUCKET --prefix datos/2025/enero/nums.csv
# Descargar la versión antigua
VERSION=$(aws s3api list-object-versions --bucket $BUCKET --prefix datos/2025/enero/nums.csv --query "Versions[?!IsLatest].VersionId" --output text)
aws s3api get-object --bucket $BUCKET --key datos/2025/enero/nums.csv --version-id $VERSION nums_version_antigua.csv

# Eliminar una versión concreta
aws s3api delete-object --bucket $BUCKET --key datos/2025/enero/nums.csv --version-id <version-id>
```

## Scripts Boto3

```bash
pip install boto3
python r1.py --bucket $BUCKET
python r2.py --bucket $BUCKET
aws s3api head-object --bucket $BUCKET --key raw/sensores/year=2026/month=10/day=07/datos_crudos.csv
python r3.py --bucket $BUCKET --prefix analytics
python r3.py --bucket $BUCKET --prefix datos
```

`r1.py` y `r2.py` aceptan además `--prefix <prefijo>` para colgar las tres capas de una ruta base. `r3.py` admite varios prefijos seguidos y pide escribir el nombre del bucket antes de borrar.

## Vaciar y eliminar el bucket

```bash
aws s3 rm s3://$BUCKET --recursive
aws s3api delete-bucket --bucket $BUCKET --region us-west-2
```

Con el versionado activo, `delete-bucket` falla con `BucketNotEmpty`, porque quedan las versiones anteriores. Se resolvió con Boto3:

```python
import boto3
b_name = "tscd-s3-pabloherreragonzalezz"
s3r = boto3.resource("s3")
b = s3r.Bucket(b_name)
b.object_versions.delete()
b.delete()
```

Comprobación final:

```bash
aws s3 ls
```
