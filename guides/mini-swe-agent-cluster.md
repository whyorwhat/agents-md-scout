# Use mini-swe-agent in the cluster
Please, follows these instructions to avoid problems with the machine:
- read carefully the previous email before logging in to the cluster. In particular, make sure you have read the documentation on how to use the cluster (it will take you a few minutes, and it will save you a lot of time later :) )
- don't access to the cluster via VSCode or other IDEs. Use ssh to log in and scp/rsync to transfer files. If you are not familiar with these commands, please read the documentation. You need to be under the USI wifi or VPN to access the machine.
- run all computations on the /scratch/nca-course/ folder. Create a subfolder for your project, to avoid cluttering the main directory. For example, you can create a folder named /scratch/nca-course/$USER
- once your computations are finished, please remember to clean up your project folder to free up space for other users. You have a limited amount of storage, shared among all users. Therefore, if you store large files or datasets and do not clean up, you may prevent other users from running their computations. Each computation also has a limit of 4 hours. If your task takes longer, re-start it afterwards.
- for each group, only one person should use the cluster at a time. If you are working in a group, please coordinate with your teammates to avoid filling up the cluster with multiple jobs.

As also mentioned in the previous email, before running mini-swe-agent (or other inference code), you should reference the HF_HOME environment to the /models folder.
Please, reply to this email with all the local models you will need for your project, so that we can make sure they are available in the /models folder in advance.