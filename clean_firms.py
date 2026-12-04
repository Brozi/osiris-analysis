from pathlib import Path

import pandas as pd


def clean_firms():
    viirs_files = [
        file
        for file in Path("./data").glob("viirs*.csv")
        if file.name != "viirs-all.csv"
    ]

    df_viirs_all = pd.concat(
        (pd.read_csv(f).assign(source_file=f.stem) for f in viirs_files),
        ignore_index=True,
    )

    # read modis data into seperate dataframes
    df_modis_archive = pd.read_csv("data/modis-archive.csv")
    df_modis_realtime = pd.read_csv("data/modis-realtime.csv")

    # read snpp data into seperate dataframes
    df_snpp_archive = pd.read_csv("data/snpp-archive.csv")
    df_snpp_realtime = pd.read_csv("data/snpp-realtime.csv")

    # concatenate two dataframes into one
    df_modis_all = pd.concat(
        [df_modis_archive, df_modis_realtime], ignore_index=True
    ).drop_duplicates()

    df_snpp_all = pd.concat(
        [df_snpp_archive, df_snpp_realtime], ignore_index=True
    ).drop_duplicates()

    # write the dataframes into files
    df_viirs_all.to_csv("data/viirs-all.csv", index=False)
    df_modis_all.to_csv("data/modis-all.csv", index=False)
    df_snpp_all.to_csv("data/snpp-all.csv", index=False)

    # concatenate the different satellite df's
    # into a single master df
    df_all = pd.concat(
        [df_modis_all, df_snpp_all, df_viirs_all], ignore_index=True
    ).drop_duplicates()

    # pad time with leading zeros
    padded_time = df_all["acq_time"].astype(str).str.zfill(4)

    # create a new datetime column with date and time together
    df_all["overpass_utc"] = pd.to_datetime(
        df_all["acq_date"] + " " + padded_time, format="%Y-%m-%d %H%M", utc=True
    )

    df_all["overpass_iso"] = df_all["overpass_utc"].dt.strftime("%Y-%m-%dT%H:%M:%SZ")

    print(df_all.info())
    print(df_all.head(10))
    print(df_all["overpass_iso"])

    df_all.to_csv("data/all-firms.csv", index=False)
    return df_all


if __name__ == "__main__":
    _ = clean_firms()
