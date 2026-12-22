# Choosing a log with a way forward

On the July course the first frog crossed two right-moving river lanes. The second frog boarded a different log. In 175 decisions it never had a safe hop ahead. Both rows moved right together. [July pictures and measurements](../open-bays/july-platforms.json)

The revision compares the visible width of the log with a platform in the next lane. When adjacent rows drift together, it favors a log with enough overlap to land. It can also step back to a counter-moving row to try another approach. On the original July pictures it first stepped back at **47.4 seconds**, then made 24 different choices across the recording. On the May winning camera it reproduced **448 of 448** decisions. [July replay](july-replay.json) · [May replay](may-replay.json)

The source patch applies to the [faster five-bay notebook](../open-bays/combined/). The patched source rebuilt the frozen notebook exactly and passed 646 tests. The two added tests cover left- and right-moving logs, missing supports and unequal speeds. [Patch with tests](reader.patch) · [Notebook identities](builds.json)

I registered the 90-second first games on July, May and unseen August before play. July’s target is two bays. May’s is another visible five-bay win. The August comparison keeps both first attempts, including any step backwards. [Registration](https://github.com/lucronn/sdcp/issues/143#issuecomment-7967141508)
