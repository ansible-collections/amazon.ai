.. _amazon.ai.sagemaker_endpoint_url_lookup:


********************************
amazon.ai.sagemaker_endpoint_url
********************************

**Look up the invocation URL of a SageMaker endpoint**


Version added: 2.1.0

.. contents::
   :local:
   :depth: 1


Synopsis
--------
- Returns the HTTPS URL used to invoke a deployed Amazon SageMaker real-time endpoint, one URL for each endpoint name given.
- The endpoint is described first, so a name that does not exist is reported according to O(on_missing).



Requirements
------------
The below requirements are needed on the local Ansible controller node that executes this lookup.

- python >= 3.9
- boto3 >= 1.38.0
- botocore >= 1.38.0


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
                         / <span style="color: red">required</span>
                    </div>
                </td>
                <td>
                </td>
                    <td>
                    </td>
                <td>
                        <div>The names of the SageMaker endpoints.</div>
                </td>
            </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>access_key</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                </td>
                    <td>
                                <div>env:AWS_ACCESS_KEY_ID</div>
                                <div>env:AWS_ACCESS_KEY</div>
                    </td>
                <td>
                        <div>AWS access key ID.</div>
                        <div>See the AWS documentation for more information about access tokens <a href='https://docs.aws.amazon.com/general/latest/gr/aws-sec-cred-types.html#access-keys-and-secret-access-keys'>https://docs.aws.amazon.com/general/latest/gr/aws-sec-cred-types.html#access-keys-and-secret-access-keys</a>.</div>
                        <div>The O(aws_access_key) and O(profile) options are mutually exclusive.</div>
                        <div>The O(aws_access_key_id) alias was added in release 5.1.0 for consistency with the AWS botocore SDK.</div>
                        <div style="font-size: small; color: darkgreen"><br/>aliases: aws_access_key_id, aws_access_key</div>
                </td>
            </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>endpoint_url</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                </td>
                    <td>
                                <div>env:AWS_URL</div>
                    </td>
                <td>
                        <div>URL to connect to instead of the default AWS endpoints.  While this can be used to connection to other AWS-compatible services the amazon.aws and community.aws collections are only tested against AWS.</div>
                        <div style="font-size: small; color: darkgreen"><br/>aliases: aws_endpoint_url</div>
                </td>
            </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>on_denied</b>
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
                        <div>Action to take if access to the endpoint is denied.</div>
                        <div>V(error) will raise a fatal error when access to the endpoint is denied.</div>
                        <div>V(skip) will silently ignore the denied endpoint.</div>
                        <div>V(warn) will skip over the denied endpoint but issue a warning.</div>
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
                        <div>Action to take if the endpoint does not exist.</div>
                        <div>V(error) will raise a fatal error when the endpoint is missing.</div>
                        <div>V(skip) will silently ignore the missing endpoint.</div>
                        <div>V(warn) will skip over the missing endpoint but issue a warning.</div>
                </td>
            </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>profile</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                </td>
                    <td>
                                <div>env:AWS_PROFILE</div>
                                <div>env:AWS_DEFAULT_PROFILE</div>
                    </td>
                <td>
                        <div>A named AWS profile to use for authentication.</div>
                        <div>See the AWS documentation for more information about named profiles <a href='https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-profiles.html'>https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-profiles.html</a>.</div>
                        <div>The O(profile) option is mutually exclusive with the O(aws_access_key), O(aws_secret_key) and O(session_token) options.</div>
                        <div style="font-size: small; color: darkgreen"><br/>aliases: aws_profile</div>
                </td>
            </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>region</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                </td>
                    <td>
                                <div>env:AWS_REGION</div>
                    </td>
                <td>
                        <div>The AWS region to use.</div>
                        <div>See the Amazon AWS documentation for more information <a href='http://docs.aws.amazon.com/general/latest/gr/rande.html#ec2_region'>http://docs.aws.amazon.com/general/latest/gr/rande.html#ec2_region</a>.</div>
                        <div style="font-size: small; color: darkgreen"><br/>aliases: aws_region</div>
                </td>
            </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>secret_key</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                </td>
                    <td>
                                <div>env:AWS_SECRET_ACCESS_KEY</div>
                                <div>env:AWS_SECRET_KEY</div>
                    </td>
                <td>
                        <div>AWS secret access key.</div>
                        <div>See the AWS documentation for more information about access tokens <a href='https://docs.aws.amazon.com/general/latest/gr/aws-sec-cred-types.html#access-keys-and-secret-access-keys'>https://docs.aws.amazon.com/general/latest/gr/aws-sec-cred-types.html#access-keys-and-secret-access-keys</a>.</div>
                        <div>The O(secret_key) and O(profile) options are mutually exclusive.</div>
                        <div>The O(aws_secret_access_key) alias was added in release 5.1.0 for consistency with the AWS botocore SDK.</div>
                        <div style="font-size: small; color: darkgreen"><br/>aliases: aws_secret_access_key, aws_secret_key</div>
                </td>
            </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>session_token</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                </td>
                    <td>
                                <div>env:AWS_SESSION_TOKEN</div>
                    </td>
                <td>
                        <div>AWS STS session token for use with temporary credentials.</div>
                        <div>See the AWS documentation for more information about access tokens <a href='https://docs.aws.amazon.com/general/latest/gr/aws-sec-cred-types.html#access-keys-and-secret-access-keys'>https://docs.aws.amazon.com/general/latest/gr/aws-sec-cred-types.html#access-keys-and-secret-access-keys</a>.</div>
                        <div>The O(session_token) and O(profile) options are mutually exclusive.</div>
                        <div style="font-size: small; color: darkgreen"><br/>aliases: aws_session_token</div>
                </td>
            </tr>
    </table>
    <br/>


Notes
-----

.. note::
   - Required IAM actions include ``sagemaker:DescribeEndpoint``.
   - O(endpoint_url) is used only for the SageMaker control-plane ``DescribeEndpoint`` call. The returned invocation URL is always built from the regional SageMaker Runtime endpoint resolved by botocore, so custom or VPC endpoint overrides do not change the URL this lookup returns.
   - **Caution:** For modules, environment variables and configuration files are read from the Ansible 'host' context and not the 'controller' context. As such, files may need to be explicitly copied to the 'host'.  For lookup and connection plugins, environment variables and configuration files are read from the Ansible 'controller' context and not the 'host' context.
   - The AWS SDK (boto3) that Ansible uses may also read defaults for credentials and other settings, such as the region, from its configuration files in the Ansible 'host' context (typically ``~/.aws/credentials``). See https://boto3.amazonaws.com/v1/documentation/api/latest/guide/credentials.html for more information.


See Also
--------

.. seealso::

   :ref:`amazon.ai.sagemaker_endpoint_module`
      The official documentation on the **amazon.ai.sagemaker_endpoint** module.
   :ref:`amazon.ai.sagemaker_endpoint_info_module`
      The official documentation on the **amazon.ai.sagemaker_endpoint_info** module.


Examples
--------

.. code-block:: yaml

    - name: Look up the invocation URL of an endpoint
      ansible.builtin.debug:
        msg: "{{ lookup('amazon.ai.sagemaker_endpoint_url', 'my-endpoint', region='us-east-1') }}"

    - name: Look up several endpoints, skipping any that do not exist
      ansible.builtin.set_fact:
        endpoint_urls: "{{ query('amazon.ai.sagemaker_endpoint_url', 'endpoint-a', 'endpoint-b', on_missing='skip') }}"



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
                            <div>The invocation URL of each SageMaker endpoint found, in the order the names were given.</div>
                    <br/>
                        <div style="font-size: smaller"><b>Sample:</b></div>
                        <div style="font-size: smaller; color: blue; word-wrap: break-word; word-break: break-all;">[&#x27;https://runtime.sagemaker.us-east-1.amazonaws.com/endpoints/my-endpoint/invocations&#x27;]</div>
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
