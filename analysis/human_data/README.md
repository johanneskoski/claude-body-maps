# Human data

The human maps come from the open dataset of Volynets, Glerean, Hietanen, Hari and Nummenmaa (2019), "Bodily maps of emotions are culturally universal", Emotion. The data are at [Zenodo record 2645846](https://zenodo.org/records/2645846) under CC BY 4.0.

The dataset is not copied into this repository. The scripts here read it from Zenodo. What this repository does hold is two small files derived from it: `embody_regions.npy` in this folder (our division of the dataset's body silhouette into 13 regions) and `results/human_average.npy` (the average of 3,950 people, 14 emotions x 13 regions). Both fall under the dataset's CC BY 4.0 licence, so keep the credit to Volynets et al. when you use them.

**Not tested since the cleanup.** The original scripts downloaded the data on 8 December 2026. The versions here were renamed and tidied afterwards without network access, so the download steps below have not been run in this form. The analysis itself (`compare_humans.py`) was rerun on the files downloaded on 8 December and gave the same numbers.

## Step by step

You need Python 3 with `numpy`, `scipy` and `Pillow`. Run the commands from the root of the repository.

1. **Look at the archive.** The file `world_emBODY.zip` is about 11.7 GB. This lists what it holds by reading only the end of the file:

   ```
   python3 analysis/human_data/remote_zip.py
   ```

2. **Get `pheno.csv`.** It has one row per person: background data and how long each emotion took to draw. It belongs to the same Zenodo record. When this page was written we could not check whether it is offered there as a separate file or sits inside the archive. If it is a separate file, download it from the record page. Otherwise take it out of the archive:

   ```
   python3 analysis/human_data/remote_zip.py pheno.csv
   ```

3. **Try a small sample first.** This fetches the first 48 people and writes their region averages:

   ```
   python3 analysis/human_data/extract_maps.py sample.npz 48
   ```

4. **Fetch everyone.** This reads all 3,954 people. It moves about 11.7 GB over the network but stores only a file of about 6 MB. The second argument limits the number of people and the third sets the number of threads (16 by default). Check `humans.npz.errors.json` afterwards: it should hold an empty list.

   ```
   python3 analysis/human_data/extract_maps.py humans.npz
   ```

5. **Compare.**

   ```
   python3 analysis/compare_humans.py humans.npz pheno.csv experiment/runs.json results/answers
   ```

   This prints P6 and P7 and writes `results/humans_p6_p7.json` and `results/human_average.npy`.

## What the scripts do with the data

- Each person's file holds one 522 x 171 picture per emotion. `extract_maps.py` reduces it to the mean value of each of the 13 regions and drops the picture. `humans.npz` holds the keys `ids` and `kartat` (maps, N x 14 x 13).
- `compare_humans.py` keeps people who drew at least 10 of the 14 emotions (3,950 of 3,954) and scales each person's maps by that person's largest absolute value.
- `humans.npz` still has one row per person. It is derived personal research data, so do not publish it. The result files hold only averages and percentiles.

## The regions

`embody_regions.py` shows how the silhouette was divided. It needs the silhouette mask of the emBODY tool (`mask.png`, 522 x 171), which is not in this repository. You do not need it unless you want to change the borders, because `embody_regions.npy` is already here. The borders follow the proportions of the coloring page our human participant used, not anatomical landmarks measured by the original authors, so they are our approximation.

## If the connection needs its own certificate

The scripts use Python's default certificates. Behind a proxy that has its own certificate, set `SSL_CERT_FILE` to that certificate bundle before running them.
