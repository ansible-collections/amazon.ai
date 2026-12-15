.. _amazon.ai.sagemaker_prebuilt_ecr_image_lookup:


**************************************
amazon.ai.sagemaker_prebuilt_ecr_image
**************************************

**Look up the ECR image URIs of prebuilt Amazon SageMaker AI containers**


Version added: 2.1.0

.. contents::
   :local:
   :depth: 1


Synopsis
--------
- Returns the Amazon ECR image URIs of AWS-owned prebuilt Amazon SageMaker AI container images for a framework, region and image scope.
- Covers Deep Learning Containers, framework containers and built-in algorithm images.
- URIs are resolved through the SageMaker Python SDK, so the correct account ID and tag scheme are used for each region and framework.
- All published versions are returned unless narrowed down with O(version), O(py_version) and O(processor).
- URIs are returned newest version first.



Requirements
------------
The below requirements are needed on the local Ansible controller node that executes this lookup.

- python >= 3.10
- sagemaker-core >= 2.24.0
- boto3 >= 1.43.90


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
                    <b>_terms</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">list</span>
                         / <span style="color: purple">elements=string</span>
                    </div>
                </td>
                <td>
                </td>
                    <td>
                    </td>
                <td>
                        <div>This lookup takes no terms.</div>
                        <div>Passing any term raises an error.</div>
                </td>
            </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>framework</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                         / <span style="color: red">required</span>
                    </div>
                </td>
                <td>
                        <ul style="margin: 0; padding: 0"><b>Choices:</b>
                                    <li>autogluon</li>
                                    <li>blazingtext</li>
                                    <li>chainer</li>
                                    <li>factorization-machines</li>
                                    <li>forecasting-deepar</li>
                                    <li>huggingface</li>
                                    <li>image-classification</li>
                                    <li>ipinsights</li>
                                    <li>kmeans</li>
                                    <li>knn</li>
                                    <li>lda</li>
                                    <li>linear-learner</li>
                                    <li>mxnet</li>
                                    <li>ntm</li>
                                    <li>object-detection</li>
                                    <li>object2vec</li>
                                    <li>pca</li>
                                    <li>pytorch</li>
                                    <li>randomcutforest</li>
                                    <li>semantic-segmentation</li>
                                    <li>seq2seq</li>
                                    <li>sklearn</li>
                                    <li>spark</li>
                                    <li>tensorflow</li>
                                    <li>xgboost</li>
                        </ul>
                </td>
                    <td>
                    </td>
                <td>
                        <div>The framework or built-in algorithm whose images to return.</div>
                </td>
            </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>image_scope</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                         / <span style="color: red">required</span>
                    </div>
                </td>
                <td>
                        <ul style="margin: 0; padding: 0"><b>Choices:</b>
                                    <li>training</li>
                                    <li>inference</li>
                                    <li>inference_graviton</li>
                                    <li>eia</li>
                                    <li>processing</li>
                        </ul>
                </td>
                    <td>
                    </td>
                <td>
                        <div>The image scope to return images for.</div>
                        <div>Not every framework offers every scope; a scope the framework does not offer is handled according to O(on_missing).</div>
                </td>
            </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>on_missing</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                        <ul style="margin: 0; padding: 0"><b>Choices:</b>
                                    <li><div style="color: blue"><b>error</b>&nbsp;&larr;</div></li>
                                    <li>skip</li>
                                    <li>warn</li>
                        </ul>
                </td>
                    <td>
                    </td>
                <td>
                        <div>Action to take when no image matches.</div>
                        <div>This covers an O(image_scope) not offered by O(framework), no version published in O(region), and filters that match no image.</div>
                        <div>It also covers a O(version) list in which no element is known for O(framework) and O(image_scope).</div>
                        <div>V(error) will raise a fatal error.</div>
                        <div>V(skip) will silently return an empty list.</div>
                        <div>V(warn) will return an empty list and issue a warning.</div>
                </td>
            </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>processor</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                        <ul style="margin: 0; padding: 0"><b>Choices:</b>
                                    <li>cpu</li>
                                    <li>gpu</li>
                        </ul>
                </td>
                    <td>
                    </td>
                <td>
                        <div>Only return images for this processor type.</div>
                        <div>Ignored for versions that publish a single image for all processors, such as built-in algorithms.</div>
                        <div>When not set, images for all processor types are returned.</div>
                </td>
            </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>py_version</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                </td>
                    <td>
                    </td>
                <td>
                        <div>Only return images for this Python version.</div>
                        <div>Accepts V(py312) or V(3.12); both are normalised to V(py312), and V(3) to V(py3).</div>
                        <div>When not set, images for all Python versions are returned.</div>
                </td>
            </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>region</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                         / <span style="color: red">required</span>
                    </div>
                </td>
                <td>
                </td>
                    <td>
                    </td>
                <td>
                        <div>The AWS region the images are published in, for example V(us-east-1).</div>
                        <div>Which regions are supported depends on the framework and version.</div>
                        <div>Versions not published in the region are omitted with a warning.</div>
                </td>
            </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>version</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">list</span>
                         / <span style="color: purple">elements=string</span>
                    </div>
                </td>
                <td>
                </td>
                    <td>
                    </td>
                <td>
                        <div>Only return images for these framework versions.</div>
                        <div>Each element is a concrete version such as V(2.5.1) or V(1.7-1), or an alias such as V(2.5) or V(latest) that the SDK resolves to a concrete version.</div>
                        <div>Versions are matched exactly, there is no prefix matching.</div>
                        <div>A version unknown for O(framework) and O(image_scope) is skipped with a warning that lists the valid versions.</div>
                        <div>When none of the requested versions is known, O(on_missing) applies.</div>
                        <div>When not set, images for all versions are returned.</div>
                </td>
            </tr>
    </table>
    <br/>


Notes
-----

.. note::
   - No AWS API call is made and no IAM permissions are required; image URIs are resolved offline by the SageMaker Python SDK.
   - ``sagemaker-core`` is not a dependency of the collection as a whole; it is only needed by this lookup and is not installed by ``pip install -r requirements.txt``.
   - Lookup plugins run in the Python interpreter of the Ansible controller, so ``sagemaker-core`` must be installed there, for example with ``pip install 'sagemaker-core>=2.24.0' six``. Setting ``ansible_python_interpreter`` has no effect on lookups.
   - ``sagemaker-core`` imports ``six`` but does not declare it as a dependency, so install ``six`` alongside it.
   - The image catalogue is the one bundled with the installed ``sagemaker-core`` package. Upgrade it to see newer images and regions.
   - The existence of an image in Amazon ECR is not verified.


See Also
--------

.. seealso::

   :ref:`amazon.ai.sagemaker_model_module`
      The official documentation on the **amazon.ai.sagemaker_model** module.
   :ref:`amazon.ai.sagemaker_training_job_module`
      The official documentation on the **amazon.ai.sagemaker_training_job** module.


Examples
--------

.. code-block:: yaml

    - name: Look up all PyTorch training images in the current region
      ansible.builtin.debug:
        msg: "{{ query('amazon.ai.sagemaker_prebuilt_ecr_image', framework='pytorch', region='us-east-1', image_scope='training') }}"

    - name: Look up PyTorch inference images for a concrete version and an alias
      ansible.builtin.set_fact:
        pytorch_images: >-
          {{ query('amazon.ai.sagemaker_prebuilt_ecr_image', framework='pytorch', region='us-east-1',
                   image_scope='inference', version=['2.5.1', '2.4']) }}

    - name: Look up the GPU image for Python 3.11
      ansible.builtin.set_fact:
        pytorch_gpu_images: >-
          {{ query('amazon.ai.sagemaker_prebuilt_ecr_image', framework='pytorch', region='us-east-1',
                   image_scope='training', version=['2.5.1'], py_version='3.11', processor='gpu') }}

    - name: Look up the image of a built-in algorithm
      ansible.builtin.set_fact:
        kmeans_image: "{{ query('amazon.ai.sagemaker_prebuilt_ecr_image', framework='kmeans', region='eu-west-1', image_scope='training') | first }}"

    - name: Return an empty list instead of failing when the framework does not offer the scope
      ansible.builtin.set_fact:
        spark_images: "{{ query('amazon.ai.sagemaker_prebuilt_ecr_image', framework='spark', region='us-east-1', image_scope='training', on_missing='skip') }}"

    - name: Create a SageMaker model from the newest matching prebuilt image
      amazon.ai.sagemaker_model:
        state: present
        model_name: "example-model"
        execution_role_arn: "arn:aws:iam::123456789012:role/SageMakerExecutionRole"
        primary_container:
          image: >-
            {{ query('amazon.ai.sagemaker_prebuilt_ecr_image', framework='xgboost', region='us-east-1',
                     image_scope='inference', version=['1.7-1']) | first }}
          model_data_url: "s3://example-bucket/model.tar.gz"



Return Values
-------------
Common return values are documented `here <https://docs.ansible.com/projects/ansible/latest/reference_appendices/common_return_values.html#common-return-values>`_, the following are the fields unique to this lookup:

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
                    <b>_raw</b>
                    <a class="ansibleOptionLink" href="#return-" title="Permalink to this return value"></a>
                    <div style="font-size: small">
                      <span style="color: purple">list</span>
                       / <span style="color: purple">elements=string</span>
                    </div>
                </td>
                <td></td>
                <td>
                            <div>The ECR image URIs of the matching prebuilt images, newest version first.</div>
                            <div>An empty list when nothing matches and O(on_missing) is V(warn) or V(skip).</div>
                    <br/>
                        <div style="font-size: smaller"><b>Sample:</b></div>
                        <div style="font-size: smaller; color: blue; word-wrap: break-word; word-break: break-all;">[&#x27;763104351884.dkr.ecr.us-east-1.amazonaws.com/pytorch-training:2.5.1-gpu-py311&#x27;, &#x27;763104351884.dkr.ecr.us-east-1.amazonaws.com/pytorch-training:2.5.1-cpu-py311&#x27;]</div>
                </td>
            </tr>
    </table>
    <br/><br/>


Status
------


Authors
~~~~~~~

- Domen Dobnikar (@domendobnikar)


.. hint::
    Configuration entries for each entry type have a low to high priority order. For example, a variable that is lower in the list will override a variable that is higher up.
