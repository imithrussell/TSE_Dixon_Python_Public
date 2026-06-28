"""
This code is to calculate T2 values from TSED Data collected at UCLH.
Input needs to be a folder path 
"""


import SimpleITK as sitk
from TSE_Dixon_Python_Public import TSED_T2calcs_functions as FW
from TSE_Dixon_Python_Public import logging_setup

logging_setup.setup_logging()


#### ~~~ //// Need to edit below fields \\\\ ~~~ ####


# paths to folders of nifti or dicom files
si_files = r"path_to_siemens_data"  # use r if on windows, remove for macs
ph_files = r"path_to_philips_data"


file_type = 'nifti' 

# Parameter values

# For nifti files TE values need to be in s
required_echo_times = ['0.02', '0.08'] # '0.027', '0.068' '0.0094', '0.076'

# choose which type of image to calculate T2 and S0 from
required_fat_water_type = ['W', 'WATER'] # ['F', 'FAT'] 
output_folder = r"path_to_output_folder"


#### ~~~ //// Do not edit below fields except to change fitting algorithm \\\\ ~~~ ####


df_imgs_Si = FW.create_files_table(si_files)
patient_ids_si = df_imgs_Si['patient_id'].unique().tolist()

df_imgs_ph = FW.create_files_table(ph_files)
patient_ids_ph = df_imgs_ph['patient_id'].unique().tolist()

for indv_patient in patient_ids_ph: 
    try:    
        T2_img, S0_img, used_TEs = FW.select_necessary_images(df_imgs_ph, required_echo_times, indv_patient, required_fat_water_type, clip_values=True)
        
        sorted_TEs = sorted([float(te) for te in used_TEs])
        te_str = "_".join([str(int(te)) for te in sorted_TEs])

        output_path_T2 = output_folder + "\T2image_" + indv_patient + "_TEs_" + te_str + "_" + required_fat_water_type[1] + ".nii"
        output_path_S0 = output_folder + "\S0image_" + indv_patient + "_TEs_" + te_str + "_" +  required_fat_water_type[1] +  ".nii"
    
    
        sitk.WriteImage(T2_img, output_path_T2)
        sitk.WriteImage(S0_img, output_path_S0)
    except Exception as e:
        print(f"Error for patient {indv_patient}: {e}")
        
df_imgs_ph_copy = df_imgs_ph.copy().drop('sitk_img', axis=1)
df_imgs_ph_copy = df_imgs_ph_copy.drop('filename', axis=1)
output_csv_path_ph = output_folder + "\philips_data_parameters_table.csv"
df_imgs_ph_copy.to_csv(output_csv_path_ph, index=False)


for indv_patient in patient_ids_si:
    try:    
        T2_img, S0_img, used_TEs = FW.select_necessary_images(df_imgs_Si, required_echo_times, indv_patient, required_fat_water_type, clip_values=True)
        
        sorted_TEs = sorted([float(te) for te in used_TEs])
        te_str = "_".join([str(int(te)) for te in sorted_TEs])
        
        output_path_T2 = output_folder + "\T2image_" + indv_patient + "_TEs_" + te_str + "_" + required_fat_water_type[1] + ".nii"
        output_path_S0 = output_folder + "\S0image_" + indv_patient + "_TEs_" + te_str + "_" +  required_fat_water_type[1] +  ".nii"
    
    
        sitk.WriteImage(T2_img, output_path_T2)
        sitk.WriteImage(S0_img, output_path_S0)
    except Exception as e:
        print(f"Error for patient {indv_patient}: {e}")

df_imgs_Si_copy = df_imgs_Si.copy().drop('sitk_img', axis=1)
df_imgs_Si_copy = df_imgs_Si_copy.drop('filename', axis=1)
output_csv_path_Si = output_folder + "\siemens_data_parameters_table.csv"
df_imgs_Si_copy.to_csv(output_csv_path_Si, index=False)
