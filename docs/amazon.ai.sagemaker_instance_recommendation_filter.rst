.. _amazon.ai.sagemaker_instance_recommendation_filter:


*******************************************
amazon.ai.sagemaker_instance_recommendation
*******************************************

**Recommend a SageMaker instance type for a model of a given size**


Version added: 2.1.0

.. contents::
   :local:
   :depth: 1


Synopsis
--------
- Returns the smallest Amazon SageMaker AI instance type whose total accelerator memory fits a model with the given number of parameters.
- Parameters are counted in decimal, so V(7b) is 7 x 10^9 parameters. Memory is compared in GiB (bytes / 2^30), the unit of the accelerator memory column in the EC2 instance type specifications.
- For O(task_type=inference), the memory needed is the number of parameters multiplied by the bytes per parameter of O(precision) (V(fp32) 4, V(fp16) 2, V(bf16) 2, V(int8) 1) and by an overhead factor of 1.4 for the KV cache, activations and runtime.
- For O(task_type=training), the memory needed is the number of parameters multiplied by 20 bytes, which is a full fine-tune with mixed precision and the Adam optimizer. Activations are not included, and O(precision) is ignored.
- The first instance type of the ordered ladder whose accelerator memory is greater than or equal to the memory needed is returned. The ladder, the same for both tasks, is V(ml.g5.2xlarge) (22 GiB), V(ml.g5.12xlarge) (89 GiB), V(ml.g5.48xlarge) (178 GiB), V(ml.p4d.24xlarge) (320 GiB), V(ml.p5.48xlarge) (640 GiB) and V(ml.p5en.48xlarge) (1128 GiB).
- The result is a heuristic memory estimate for a single instance. It assumes that the model is split across the GPUs of the instance, with tensor parallelism for inference and sharded training state (FSDP or DeepSpeed ZeRO-3) for training.
- Host vCPU, RAM, network and price are not considered, and the filter does not check that the instance type is offered in the Region of the user.
- The filter fails when no instance type considered is large enough.




Parameters
----------

.. raw:: html

    <table  border=0 cellpadding=0 class="documentation-table">
        <tr>
            <th colspan="1">Parameter</th>
            <th>Choices/<font color="blue">Defaults</font></th>
                <th>Configuration</th>
            <th width="100%">Comments</th>
        </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>_input</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">raw</span>
                         / <span style="color: red">required</span>
                    </div>
                </td>
                <td>
                </td>
                    <td>
                    </td>
                <td>
                        <div>The number of parameters of the model.</div>
                        <div>A string with a suffix V(b) for billions or V(m) for millions, in either case, such as V(7b), V(7.5B) or V(350m). A number without a suffix is a number of billions.</div>
                        <div>Must be a positive, finite string, integer or float. A null value, an empty string, a boolean or any other type makes the filter fail.</div>
                </td>
            </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>family</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                        <ul style="margin: 0; padding: 0"><b>Choices:</b>
                                    <li>g5</li>
                                    <li>p4d</li>
                                    <li>p5</li>
                                    <li>p5en</li>
                        </ul>
                        <b>Default:</b><br/><div style="color: blue">null</div>
                </td>
                    <td>
                    </td>
                <td>
                        <div>Restrict the choice to the instance types of one instance family of the ladder.</div>
                        <div>If omitted, no family restriction applies and all the instance types of the ladder are considered.</div>
                </td>
            </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>precision</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                        <ul style="margin: 0; padding: 0"><b>Choices:</b>
                                    <li>fp32</li>
                                    <li>fp16</li>
                                    <li><div style="color: blue"><b>bf16</b>&nbsp;&larr;</div></li>
                                    <li>int8</li>
                        </ul>
                </td>
                    <td>
                    </td>
                <td>
                        <div>The numeric precision of the model weights, which sets the bytes per parameter.</div>
                        <div>Used only for O(task_type=inference). It is ignored for O(task_type=training).</div>
                </td>
            </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>task_type</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                        <ul style="margin: 0; padding: 0"><b>Choices:</b>
                                    <li><div style="color: blue"><b>inference</b>&nbsp;&larr;</div></li>
                                    <li>training</li>
                        </ul>
                </td>
                    <td>
                    </td>
                <td>
                        <div>Whether to size the instance for serving the model or for fine-tuning it.</div>
                </td>
            </tr>
    </table>
    <br/>


Notes
-----

.. note::
   - The accelerator memory of each instance type comes from the EC2 accelerated computing instance specifications at https://docs.aws.amazon.com/ec2/latest/instancetypes/ac.html.
   - The 20 bytes per parameter for training come from https://docs.aws.amazon.com/sagemaker/latest/dg/model-parallel-intro-v2.html.
   - The bytes per parameter for inference come from https://docs.djl.ai/master/docs/serving/serving/docs/lmi/deployment_guide/instance-type-selection.html.
   - The overhead factor of 1.4 for inference is not an AWS figure. It is chosen so that each estimate falls in the same accelerator memory tier as an instance type that the instance type selection table of the Large Model Inference (LMI) deployment guide, or the default inference instance type of SageMaker JumpStart, gives for that model size.
   - Within a tier, the filter returns the smallest instance type, so it can differ from those recommendations. For a 7 billion parameter model, the LMI table gives V(ml.g5.4xlarge) and the filter returns V(ml.g5.2xlarge), both with one A10G GPU.
   - O(task_type=training) sizes a full fine-tune. The default fine-tunes of SageMaker JumpStart use LoRA and run on smaller instance types. A full fine-tune of a model larger than about 60 billion parameters needs multi-node training, which this filter does not size.
   - For recommendations measured on real endpoints, use SageMaker Inference Recommender.


See Also
--------

.. seealso::

   :ref:`amazon.ai.sagemaker_training_job_module`
      The official documentation on the **amazon.ai.sagemaker_training_job** module.
   :ref:`amazon.ai.sagemaker_endpoint_config_module`
      The official documentation on the **amazon.ai.sagemaker_endpoint_config** module.
   `Amazon SageMaker Inference Recommender <https://docs.aws.amazon.com/sagemaker/latest/dg/inference-recommender.html>`_
       Measured instance type recommendations.


Examples
--------

.. code-block:: yaml

    # Inference with the default precision (bf16)
    inference_instance: "{{ '7b' | amazon.ai.sagemaker_instance_recommendation }}"
    # => ml.g5.2xlarge

    # A bare number is a number of billions
    billions_instance: "{{ 13 | amazon.ai.sagemaker_instance_recommendation }}"
    # => ml.g5.12xlarge

    # Full fine-tune
    training_instance: "{{ '7b' | amazon.ai.sagemaker_instance_recommendation(task_type='training') }}"
    # => ml.g5.48xlarge

    # Inference with 8-bit weights
    int8_instance: "{{ '70b' | amazon.ai.sagemaker_instance_recommendation(precision='int8') }}"
    # => ml.g5.48xlarge

    # Restrict the choice to one instance family
    p5_instance: "{{ '7b' | amazon.ai.sagemaker_instance_recommendation(family='p5') }}"
    # => ml.p5.48xlarge

    # Models measured in millions of parameters
    millions_instance: "{{ '350m' | amazon.ai.sagemaker_instance_recommendation(task_type='training') }}"
    # => ml.g5.2xlarge



Return Values
-------------
Common return values are documented `here <https://docs.ansible.com/projects/ansible/latest/reference_appendices/common_return_values.html#common-return-values>`_, the following are the fields unique to this filter:

.. raw:: html

    <table border=0 cellpadding=0 class="documentation-table">
        <tr>
            <th colspan="1">Key</th>
            <th>Returned</th>
            <th width="100%">Description</th>
        </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="return-"></div>
                    <b>_value</b>
                    <a class="ansibleOptionLink" href="#return-" title="Permalink to this return value"></a>
                    <div style="font-size: small">
                      <span style="color: purple">string</span>
                    </div>
                </td>
                <td></td>
                <td>
                            <div>The recommended SageMaker instance type.</div>
                    <br/>
                        <div style="font-size: smaller"><b>Sample:</b></div>
                        <div style="font-size: smaller; color: blue; word-wrap: break-word; word-break: break-all;">ml.g5.12xlarge</div>
                </td>
            </tr>
    </table>
    <br/><br/>


Status
------


Authors
~~~~~~~

- Matej Artač (@matejart)


.. hint::
    Configuration entries for each entry type have a low to high priority order. For example, a variable that is lower in the list will override a variable that is higher up.
