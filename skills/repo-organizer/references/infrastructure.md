# Infrastructure, homelab and config repos

Paths here are often tied to running systems. In application code a bad move fails a build. Here it can detach a database volume or delete live resources, sometimes with no error. Treat every item under "Dangerous moves" as a question for the user, and never run apply, up, down, sync or a playbook as part of reorganizing.

## Layout

Separate by layer, since layers change at different rates and use different tools:

```
terraform/     create machines, networks, DNS
ansible/       configure machines
kubernetes/    or  stacks/   what runs on them
docs/          network map, runbooks, recovery steps
scripts/
```
Use only the layers that exist. A homelab that is all Compose needs just `stacks/` and `docs/`.

**Docker Compose**: one folder per stack that starts and stops together.
```
stacks/
  media/       compose.yaml  .env.example  config/
  monitoring/  compose.yaml  .env.example  config/
```
Config files sit with their stack. Data doesn't belong in the repo tree.

**Ansible**: follow the documented layout, because lookup depends on it: `roles/<name>/{tasks,handlers,templates,files,defaults,meta}/`, `group_vars/` and `host_vars/` beside the inventory or the playbooks. With several environments, use `inventories/<env>/`, each with its own vars. If playbooks move into `playbooks/`, set `roles_path` in `ansible.cfg`.

**Terraform**: reusable code in `modules/`, one root module per separately applied unit in `environments/<env>/` or per stack. Within a module, `main.tf`, `variables.tf`, `outputs.tf`, `providers.tf`, `terraform.tf`, splitting `main.tf` by subject (`network.tf`) when it grows. Moving blocks between files in the same folder is always safe, since Terraform reads the folder as a whole.

**Kubernetes / GitOps**: `apps/<namespace>/<app>/` holding everything for that app, with cluster-wide pieces apart from apps. For several clusters, `clusters/<name>/` chooses what each one runs.

**Hosts**: `hosts/<hostname>/` mirroring real paths (`etc/nginx/...`) makes it obvious where a file belongs on the machine.

## Dangerous moves

**Compose project name.** Without `name:` in the file, `-p` or `COMPOSE_PROJECT_NAME`, Compose takes the project name from the folder name, and prefixes volumes, networks and containers with it. Rename the folder and the next `up` creates new, empty volumes while the old data sits unattached. Before moving, find the current name with `docker compose ls` (ask the user to run it if you can't reach the host) and pin it with a top-level `name:`. Also check bind mounts (`./config`), which resolve from the Compose file's folder, any host data directory living beside the file, and an untracked `.env` that git won't move.

**Terraform state.** Moving a resource into or out of a module changes its address, and Terraform plans a destroy and create. Add a `moved` block. Moving a root module's folder is safe with a remote backend whose key is unchanged. With local state, the untracked `terraform.tfstate` must move too. `moved` doesn't work across separate states. The user should see `terraform plan` report no changes before anyone applies.

**GitOps pruning.** Flux and Argo CD can delete what disappears from a path. Moving a manifest from one Flux Kustomization to another with `prune: true` can delete the live resource, including volume claims. Moving an app's folder while updating `path:` in the same commit, with the object's name unchanged, is the safer case. For anything else, turn pruning off first, move, let it reconcile, then turn it back on. These controllers act on merge, so the plan must say so.

**Things installed on hosts.** Cron, systemd units, symlinks and `git pull` deploy scripts hold absolute paths such as `/opt/homelab/scripts/backup.sh`. A backup job that stops running makes no noise. Search the repo for the deployed path, and ask what runs on the hosts from this checkout.

**Submodules, remote bases and other repos** that reference `//path?ref=main` will break on merge.

## Secrets

Look for tracked `.env`, keys, kubeconfigs, state files and unencrypted vault files. Report names only, never values. Moving or deleting the file doesn't help once it was pushed: the credential must be rotated, and rewriting history is a separate decision for the user. Keep `.env.example` with names and no values. For encrypted files, check that path rules in `.sops.yaml` still match after the move, since a file that stops matching may be saved in plain text next time.

## Checks that touch nothing live

`docker compose -f <file> config`, compared before and after (it also shows the resolved project and volume names), `ansible-playbook --syntax-check`, `ansible-inventory --graph`, `terraform fmt -check` and `terraform validate`, `kubectl kustomize <dir>` compared before and after, `shellcheck`. Comparing rendered output is the strongest evidence, since a pure move should render the same apart from paths.

`docker compose config` prints resolved secrets, so compare it without pasting it into the conversation.

## Models to compare against

- `onedr0p/home-ops`: Kubernetes homelab, one folder per app inside its namespace
- Ansible docs, "Sample Ansible setup"
- HashiCorp's Terraform style guide
- Docker docs, "Specify a project name"
