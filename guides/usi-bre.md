# Use USI bre cluster
Before running any scripts, please make sure to read the ENTIRE documentation carefully. Running jobs on a SLURM cluster is very different from running them on a regular server, and incorrect usage can potentially affect the stability of the entire cluster.
To avoid any issues, we strongly recommend starting with the tutorial scripts provided in the documentation. Once you feel confident that you understand how to use SLURM properly, you can move on to running your own scripts.
 
A few important things to keep in mind:
- Do not connect to the cluster using VS Code or any other IDE. Instead, transfer your code using scp or rsync and run your scripts directly from the terminal.
- Run all computations in /scratch/nca-course and store your output files in /projects/nca-course. Since these directories are shared with other students in the course, we recommend creating a folder with your name to keep your files organized. You can find more details about the /scratch and /projects directories in the documentation.
- Use only models already downloaded in `/models/hub`, correctly pointing the HuggingFace cache directory to this folder. If the model you need for your project is not there, please let us know so that we can download it for you.
- Be mindful of disk space. You have a limited disk quota, so please avoid storing large files on the cluster unnecessarily. Keep only the files you need and transfer large output files to your local machine once your computations are complete.